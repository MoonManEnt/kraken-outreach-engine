"""
Sprint 1 acceptance criteria:
1. Prospecting trigger produces >= 1 discovered prospect records within one run
2. Every action recorded in agent_runs
3. Disqualification flags appear correctly on flagged prospects
4. Enrichment advances prospects from Discovered → Enriched
"""
import uuid
import pytest
from sqlalchemy import select, func
from koe.agents.prospecting import ProspectingAgent
from koe.agents.enrichment import EnrichmentAgent
from koe.integrations.apollo import MockApolloAdapter
from koe.integrations.hunter import MockHunterAdapter
from koe.db.models import Prospect, AgentRun


ICP_CONFIG = {
    "id": str(uuid.uuid4()),
    "name": "Test CRE ICP",
    "industry_filters": {"values": ["Commercial Real Estate"]},
    "revenue_band_filters": {"values": ["$10M-$50M"]},
    "geography_filters": {"values": ["Austin, TX"]},
    "role_title_filters": {"values": ["VP of Operations"]},
}


@pytest.mark.asyncio
async def test_acceptance_pipeline(db_session):
    # Step 1: Prospect 7 companies (mock returns up to 7)
    prospecting_agent = ProspectingAgent(
        apollo_adapter=MockApolloAdapter(),
        session=db_session,
        icp_config=ICP_CONFIG,
    )
    p_result = await prospecting_agent.run(max_results=7)
    assert p_result.status == "success"
    discovered = p_result.output_summary["inserted"]
    assert discovered >= 1

    # Step 2: Enrich all discovered
    enrichment_agent = EnrichmentAgent(
        hunter_adapter=MockHunterAdapter(),
        session=db_session,
        disqualification_rules={"banned_domains": [], "min_email_score": 0},
    )
    e_result = await enrichment_agent.enrich_pending(limit=50)
    assert e_result.status == "success"

    enriched_count = (
        await db_session.execute(
            select(func.count(Prospect.id)).where(Prospect.pipeline_stage == "Enriched")
        )
    ).scalar()
    assert enriched_count >= 1

    # Step 3: All actions recorded in agent_runs
    run_count = (await db_session.execute(select(func.count(AgentRun.id)))).scalar()
    assert run_count >= 2

    # Step 4: Disqualification flags work
    bad_prospect = Prospect(
        id=str(uuid.uuid4()),
        company_name="Spam Co",
        company_domain="spam.com",
        contact_name="Bad Actor",
        contact_email="bad@spam.com",
        pipeline_stage="Discovered",
        source="test",
    )
    db_session.add(bad_prospect)
    await db_session.commit()

    bad_agent = EnrichmentAgent(
        hunter_adapter=MockHunterAdapter(),
        session=db_session,
        disqualification_rules={"banned_domains": ["spam.com"], "min_email_score": 30},
    )
    await bad_agent.enrich_prospect(bad_prospect.id)
    await db_session.refresh(bad_prospect)
    assert bad_prospect.disqualification_flags is not None
    assert bad_prospect.pipeline_stage == "Discovered"
