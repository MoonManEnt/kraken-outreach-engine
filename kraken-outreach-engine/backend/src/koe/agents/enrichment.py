import uuid
from datetime import datetime, UTC
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from koe.agents.base import BaseAgent, AgentRunResult
from koe.db.models import Prospect, AgentRun
from koe.integrations.base import EmailVerificationAdapter
from koe.observability.logging import get_logger

logger = get_logger(__name__)

REQUIRED_ENRICHMENT_FIELDS = ["contact_email", "contact_name", "company_domain"]


class EnrichmentAgent(BaseAgent):
    name = "enrichment"

    def __init__(
        self,
        hunter_adapter: EmailVerificationAdapter,
        session: AsyncSession,
        disqualification_rules: dict,
    ):
        self._hunter = hunter_adapter
        self._session = session
        self._rules = disqualification_rules

    async def run(self, limit: int = 20) -> AgentRunResult:
        """Satisfy BaseAgent ABC — delegates to enrich_pending."""
        return await self.enrich_pending(limit=limit)

    async def enrich_prospect(self, prospect_id: str) -> AgentRunResult:
        started = datetime.now(UTC)
        result = AgentRunResult(
            agent_name=self.name,
            trigger_source="scheduled",
            status="success",
            input_payload={"prospect_id": prospect_id},
            started_at=started,
        )
        try:
            prospect = await self._session.get(Prospect, prospect_id)
            if not prospect or prospect.pipeline_stage != "Discovered":
                result.status = "error"
                result.error_message = f"Prospect {prospect_id} not in Discovered stage"
                return result

            flags = self._check_disqualification(prospect)
            if flags:
                prospect.disqualification_flags = flags
                await self._session.commit()
                result.output_summary = {"disqualified": True, "flags": flags}
                result.prospects_affected = 1
                return result

            if prospect.contact_email:
                verification = await self._hunter.verify_email(prospect.contact_email)
                prospect.contact_email_verified = verification["deliverable"]
                if verification["score"] < self._rules.get("min_email_score", 30):
                    prospect.disqualification_flags = {"low_email_score": verification["score"]}
                    await self._session.commit()
                    result.output_summary = {"disqualified": True, "flags": prospect.disqualification_flags}
                    result.prospects_affected = 1
                    return result

            prospect.pipeline_stage = "Enriched"
            prospect.enrichment_status = "complete"
            await self._session.commit()
            result.prospects_affected = 1
            result.output_summary = {"enriched": True}
        except Exception as exc:
            logger.error("enrichment_agent_error: %s", str(exc))
            result.status = "error"
            result.error_message = str(exc)
        finally:
            result.completed_at = datetime.now(UTC)
            result.duration_ms = int((result.completed_at - started).total_seconds() * 1000)
            await self._write_run_log(result)
        return result

    async def enrich_pending(self, limit: int = 20) -> AgentRunResult:
        started = datetime.now(UTC)
        rows = (
            await self._session.execute(
                select(Prospect)
                .where(Prospect.pipeline_stage == "Discovered")
                .limit(limit)
            )
        ).scalars().all()
        total_affected = 0
        for p in rows:
            r = await self.enrich_prospect(p.id)
            if r.status == "success":
                total_affected += r.prospects_affected
        return AgentRunResult(
            agent_name=self.name,
            trigger_source="batch",
            status="success",
            prospects_affected=total_affected,
            started_at=started,
            completed_at=datetime.now(UTC),
        )

    def _check_disqualification(self, prospect: Prospect) -> dict:
        flags = {}
        banned = self._rules.get("banned_domains", [])
        if prospect.company_domain in banned:
            flags["banned_domain"] = prospect.company_domain
        if not all(getattr(prospect, f) for f in REQUIRED_ENRICHMENT_FIELDS):
            flags["missing_required_fields"] = [
                f for f in REQUIRED_ENRICHMENT_FIELDS if not getattr(prospect, f)
            ]
        return flags

    async def _write_run_log(self, result: AgentRunResult) -> None:
        self._session.add(AgentRun(
            id=str(uuid.uuid4()),
            agent_name=result.agent_name,
            trigger_source=result.trigger_source,
            input_payload=result.input_payload,
            output_summary=result.output_summary,
            prospects_affected=result.prospects_affected,
            status=result.status,
            error_message=result.error_message,
            duration_ms=result.duration_ms,
            started_at=result.started_at,
            completed_at=result.completed_at,
        ))
        await self._session.commit()
