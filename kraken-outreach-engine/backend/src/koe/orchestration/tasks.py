import asyncio
import concurrent.futures
from datetime import datetime, UTC
from sqlalchemy import select, func
from koe.orchestration.celery_app import app
from koe.config import get_settings
from koe.db.session import AsyncSessionLocal
from koe.db.models import ICPDefinition, OutboundMessage, Prospect, PipelineTransition
from koe.agents.prospecting import ProspectingAgent
from koe.agents.enrichment import EnrichmentAgent
from koe.agents.outreach import OutreachAgent
from koe.integrations.apollo import ApolloAdapter, MockApolloAdapter
from koe.integrations.hunter import HunterAdapter, MockHunterAdapter
from koe.integrations.gmail import GmailAdapter, MockGmailAdapter
from koe.observability.logging import get_logger

logger = get_logger(__name__)


def _run_async(coro):
    """Run an async coroutine from a sync Celery task, safe under all pool types."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()
    return asyncio.run(coro)


def _get_apollo():
    s = get_settings()
    if s.mock_integrations:
        return MockApolloAdapter()
    return ApolloAdapter(api_key=s.apollo_api_key)


def _get_hunter():
    s = get_settings()
    if s.mock_integrations:
        return MockHunterAdapter()
    return HunterAdapter(api_key=s.hunter_api_key)


def _get_gmail():
    s = get_settings()
    if s.mock_integrations:
        return MockGmailAdapter()
    return GmailAdapter(
        client_id=s.gmail_client_id,
        client_secret=s.gmail_client_secret,
        refresh_token=s.gmail_refresh_token,
    )


def _get_outreach_agent(session):
    s = get_settings()
    api_key = "" if s.mock_integrations else s.anthropic_api_key
    return OutreachAgent(session=session, anthropic_api_key=api_key)


@app.task(
    name="koe.orchestration.tasks.run_prospecting_all_icps",
    max_retries=3,
    default_retry_delay=60,
)
def run_prospecting_all_icps():
    async def _run():
        async with AsyncSessionLocal() as session:
            icps = (
                await session.execute(
                    select(ICPDefinition).where(ICPDefinition.active.is_(True))
                )
            ).scalars().all()
            apollo = _get_apollo()
            for icp in icps:
                agent = ProspectingAgent(
                    apollo_adapter=apollo,
                    session=session,
                    icp_config={
                        "id": icp.id,
                        "name": icp.name,
                        "industry_filters": icp.industry_filters or {},
                        "revenue_band_filters": icp.revenue_band_filters or {},
                        "geography_filters": icp.geography_filters or {},
                        "role_title_filters": icp.role_title_filters or {},
                    },
                )
                await agent.run(max_results=50)
    _run_async(_run())


@app.task(
    name="koe.orchestration.tasks.run_enrichment_batch",
    max_retries=3,
    default_retry_delay=60,
)
def run_enrichment_batch(limit: int = 20):
    async def _run():
        async with AsyncSessionLocal() as session:
            agent = EnrichmentAgent(
                hunter_adapter=_get_hunter(),
                session=session,
                disqualification_rules={"banned_domains": [], "min_email_score": 30},
            )
            await agent.enrich_pending(limit=limit)
    _run_async(_run())


@app.task(
    name="koe.orchestration.tasks.trigger_prospecting_for_icp",
    max_retries=3,
    default_retry_delay=60,
)
def trigger_prospecting_for_icp(icp_id: str, max_results: int = 50):
    async def _run():
        async with AsyncSessionLocal() as session:
            icp = await session.get(ICPDefinition, icp_id)
            if not icp:
                return
            agent = ProspectingAgent(
                apollo_adapter=_get_apollo(),
                session=session,
                icp_config={
                    "id": icp.id,
                    "name": icp.name,
                    "industry_filters": icp.industry_filters or {},
                    "revenue_band_filters": icp.revenue_band_filters or {},
                    "geography_filters": icp.geography_filters or {},
                    "role_title_filters": icp.role_title_filters or {},
                },
            )
            await agent.run(max_results=max_results)
    _run_async(_run())


@app.task(
    name="koe.orchestration.tasks.run_outreach_batch",
    max_retries=3,
    default_retry_delay=60,
)
def run_outreach_batch(limit: int = 20):
    async def _run():
        async with AsyncSessionLocal() as session:
            agent = _get_outreach_agent(session)
            await agent.run(limit=limit)
    _run_async(_run())


@app.task(
    name="koe.orchestration.tasks.send_approved_message",
    max_retries=3,
    default_retry_delay=30,
)
def send_approved_message(outbound_message_id: str):
    async def _run():
        async with AsyncSessionLocal() as session:
            msg = await session.get(OutboundMessage, outbound_message_id)
            if not msg or msg.status != "approved":
                return  # already sent, rejected, or not found

            settings = get_settings()
            today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
            sent_today = (
                await session.execute(
                    select(func.count(OutboundMessage.id)).where(
                        OutboundMessage.status == "sent",
                        OutboundMessage.sent_at >= today_start,
                    )
                )
            ).scalar() or 0

            if sent_today >= settings.max_first_touch_sends_per_day:
                logger.warning(
                    "daily_volume_cap_reached: sent=%d cap=%d",
                    sent_today,
                    settings.max_first_touch_sends_per_day,
                )
                return  # message stays approved; next scheduled run will pick it up

            prospect = await session.get(Prospect, msg.prospect_id)
            if not prospect or not prospect.contact_email:
                msg.status = "failed"
                msg.failure_reason = "no_contact_email"
                await session.commit()
                return

            gmail = _get_gmail()
            send_result = await gmail.send_email(
                to=prospect.contact_email,
                subject=msg.subject or "(No Subject)",
                body=msg.body,
                from_email=settings.gmail_from_address or "noreply@vpgai.com",
            )

            now = datetime.now(UTC)
            msg.status = "sent"
            msg.sent_at = now
            msg.thread_id = send_result["thread_id"]
            msg.message_id = send_result["message_id"]

            prev_stage = prospect.pipeline_stage
            prospect.pipeline_stage = "Contacted"
            session.add(PipelineTransition(
                prospect_id=prospect.id,
                from_stage=prev_stage,
                to_stage="Contacted",
                triggered_by="outreach_agent",
                reason=f"First-touch email sent via Gmail (msg_id={send_result['message_id']})",
            ))
            await session.commit()
            logger.info(
                "email_sent: prospect=%s msg_id=%s",
                prospect.id,
                send_result["message_id"],
            )
    _run_async(_run())
