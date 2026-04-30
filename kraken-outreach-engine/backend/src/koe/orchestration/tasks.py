import asyncio
from koe.orchestration.celery_app import app
from koe.config import get_settings
from koe.db.session import AsyncSessionLocal
from koe.db.models import ICPDefinition
from koe.agents.prospecting import ProspectingAgent
from koe.agents.enrichment import EnrichmentAgent
from koe.integrations.apollo import ApolloAdapter, MockApolloAdapter
from koe.integrations.hunter import HunterAdapter, MockHunterAdapter
from sqlalchemy import select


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


@app.task(name="koe.orchestration.tasks.run_prospecting_all_icps")
def run_prospecting_all_icps():
    async def _run():
        async with AsyncSessionLocal() as session:
            icps = (
                await session.execute(
                    select(ICPDefinition).where(ICPDefinition.active == True)
                )
            ).scalars().all()
            for icp in icps:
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
                await agent.run(max_results=50)
    asyncio.run(_run())


@app.task(name="koe.orchestration.tasks.run_enrichment_batch")
def run_enrichment_batch(limit: int = 20):
    async def _run():
        async with AsyncSessionLocal() as session:
            agent = EnrichmentAgent(
                hunter_adapter=_get_hunter(),
                session=session,
                disqualification_rules={"banned_domains": [], "min_email_score": 30},
            )
            await agent.enrich_pending(limit=limit)
    asyncio.run(_run())


@app.task(name="koe.orchestration.tasks.trigger_prospecting_for_icp")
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
    asyncio.run(_run())
