import asyncio
import concurrent.futures
from koe.orchestration.celery_app import app
from koe.config import get_settings
from koe.db.session import AsyncSessionLocal
from koe.db.models import ICPDefinition
from koe.agents.prospecting import ProspectingAgent
from koe.agents.enrichment import EnrichmentAgent
from koe.integrations.apollo import ApolloAdapter, MockApolloAdapter
from koe.integrations.hunter import HunterAdapter, MockHunterAdapter
from sqlalchemy import select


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
