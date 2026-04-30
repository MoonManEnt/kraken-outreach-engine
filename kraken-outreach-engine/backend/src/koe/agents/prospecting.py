import uuid
from datetime import datetime, UTC
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from koe.agents.base import BaseAgent, AgentRunResult
from koe.db.models import Prospect, AgentRun
from koe.integrations.base import ProspectingAdapter
from koe.observability.logging import get_logger

logger = get_logger(__name__)


class ProspectingAgent(BaseAgent):
    name = "prospecting"

    def __init__(
        self,
        apollo_adapter: ProspectingAdapter,
        session: AsyncSession,
        icp_config: dict,
    ):
        self._adapter = apollo_adapter
        self._session = session
        self._icp = icp_config

    async def run(self, max_results: int = 50) -> AgentRunResult:
        started = datetime.now(UTC)
        result = AgentRunResult(
            agent_name=self.name,
            trigger_source="scheduled",
            status="success",
            input_payload={"icp_id": self._icp["id"], "max_results": max_results},
            started_at=started,
        )
        try:
            raw = await self._adapter.search_people(
                industries=self._icp.get("industry_filters", {}).get("values", []),
                revenue_bands=self._icp.get("revenue_band_filters", {}).get("values", []),
                geographies=self._icp.get("geography_filters", {}).get("values", []),
                role_titles=self._icp.get("role_title_filters", {}).get("values", []),
                max_results=max_results,
            )
            discovered = len(raw)
            inserted, deduped = await self._upsert_prospects(raw)
            result.prospects_affected = inserted
            result.output_summary = {
                "discovered": discovered,
                "inserted": inserted,
                "deduped_count": deduped,
            }
        except Exception as exc:
            logger.error("prospecting_agent_error: %s", str(exc))
            result.status = "error"
            result.error_message = str(exc)
        finally:
            result.completed_at = datetime.now(UTC)
            result.duration_ms = int(
                (result.completed_at - started).total_seconds() * 1000
            )
            await self._write_run_log(result)
        return result

    async def _upsert_prospects(self, raw: list[dict]) -> tuple[int, int]:
        if not raw:
            return 0, 0
        # Fetch all existing (company_domain, contact_name) pairs for this batch
        # in one query rather than one SELECT per prospect (eliminates N+1 pattern).
        incoming_pairs = [(p["company_domain"], p["contact_name"]) for p in raw]
        incoming_domains = [pair[0] for pair in incoming_pairs]
        rows = (await self._session.execute(
            select(Prospect.company_domain, Prospect.contact_name).where(
                Prospect.company_domain.in_(incoming_domains)
            )
        )).all()
        existing = {(r[0], r[1]) for r in rows}
        to_insert = [p for p in raw if (p["company_domain"], p["contact_name"]) not in existing]
        deduped = len(raw) - len(to_insert)
        for p in to_insert:
            # Map only columns present on the Prospect model.
            # MockApolloAdapter returns: company_name, company_domain, industry,
            # revenue_band, geography, contact_name, contact_role, contact_email,
            # linkedin_url, source, source_metadata.
            prospect = Prospect(
                id=str(uuid.uuid4()),
                company_name=p["company_name"],
                company_domain=p["company_domain"],
                industry=p.get("industry"),
                revenue_band=p.get("revenue_band"),
                geography=p.get("geography"),
                contact_name=p["contact_name"],
                contact_role=p.get("contact_role"),
                contact_email=p.get("contact_email"),
                linkedin_url=p.get("linkedin_url"),
                source=p["source"],
                source_metadata=p.get("source_metadata"),
                pipeline_stage="Discovered",
            )
            self._session.add(prospect)
        if to_insert:
            await self._session.commit()
        return len(to_insert), deduped

    async def _write_run_log(self, result: AgentRunResult) -> None:
        run = AgentRun(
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
        )
        self._session.add(run)
        await self._session.commit()
