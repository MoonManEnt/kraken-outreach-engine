import uuid
from datetime import datetime, UTC
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from koe.agents.base import BaseAgent, AgentRunResult
from koe.db.models import Prospect, OutboundMessage
from koe.observability.logging import get_logger

logger = get_logger(__name__)


class OutreachAgent(BaseAgent):
    name = "outreach"

    def __init__(self, session: AsyncSession, anthropic_api_key: str = ""):
        self._session = session
        self._api_key = anthropic_api_key

    async def run(self, limit: int = 20) -> AgentRunResult:
        started = datetime.now(UTC)
        result = AgentRunResult(
            agent_name=self.name,
            trigger_source="scheduled",
            status="success",
            started_at=started,
        )
        try:
            prospects = await self._find_enriched_without_message(limit)
            for prospect in prospects:
                subject, body = await self._generate_email(prospect)
                self._session.add(OutboundMessage(
                    id=str(uuid.uuid4()),
                    prospect_id=prospect.id,
                    channel="email",
                    subject=subject,
                    body=body,
                    generated_by_agent=self.name,
                    status="pending_approval",
                    sequence_step=1,
                ))
            if prospects:
                await self._session.commit()
            result.prospects_affected = len(prospects)
            result.output_summary = {"messages_queued": len(prospects)}
        except Exception as exc:
            logger.error("outreach_agent_error: %s", str(exc))
            result.status = "error"
            result.error_message = str(exc)
        finally:
            result.completed_at = datetime.now(UTC)
            result.duration_ms = int(
                (result.completed_at - started).total_seconds() * 1000
            )
            await self._write_run_log(result)
        return result

    async def _find_enriched_without_message(self, limit: int) -> list[Prospect]:
        existing_sq = select(OutboundMessage.prospect_id).where(
            OutboundMessage.status.in_(["pending_approval", "approved", "sent"])
        )
        rows = (
            await self._session.execute(
                select(Prospect)
                .where(Prospect.pipeline_stage == "Enriched")
                .where(~Prospect.id.in_(existing_sq))
                .limit(limit)
            )
        ).scalars().all()
        return list(rows)

    async def _generate_email(self, prospect: Prospect) -> tuple[str, str]:
        if not self._api_key:
            return self._mock_email(prospect)
        import json
        import anthropic
        client = anthropic.AsyncAnthropic(api_key=self._api_key)
        resp = await client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=512,
            system=(
                "You are a concise B2B cold email copywriter for VPG, an AI consultancy. "
                "Write 3-4 sentences: acknowledge the contact's role, name one AI-driven "
                "operational problem they likely face, offer a specific outcome VPG delivers, "
                "and ask for a 15-minute call. Tone: peer-to-peer, no hype."
            ),
            messages=[{
                "role": "user",
                "content": (
                    f"Write a cold email for {prospect.contact_name}, "
                    f"{prospect.contact_role or 'leader'} at "
                    f"{prospect.company_name} ({prospect.industry or 'B2B'}). "
                    'Return JSON only: {"subject": "...", "body": "..."}'
                ),
            }],
        )
        try:
            data = json.loads(resp.content[0].text)
            return data["subject"], data["body"]
        except (json.JSONDecodeError, KeyError):
            logger.warning("llm_json_parse_failed: raw=%s", resp.content[0].text[:300])
            return self._mock_email(prospect)

    def _mock_email(self, prospect: Prospect) -> tuple[str, str]:
        first_name = prospect.contact_name.split()[0]
        subject = f"AI-driven ops for {prospect.company_name}"
        body = (
            f"Hi {first_name},\n\n"
            f"Running {prospect.industry or 'commercial'} operations at scale means your team "
            f"spends hours on tasks that AI can handle in minutes. "
            f"VPG has helped {prospect.contact_role or 'leaders'} like you reclaim "
            f"10+ hours/week through targeted automation.\n\n"
            f"Worth a 15-minute call this week?\n\nBest,\nReginald"
        )
        return subject, body
