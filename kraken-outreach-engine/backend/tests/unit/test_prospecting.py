import pytest
from koe.agents.prospecting import ProspectingAgent
from koe.integrations.apollo import MockApolloAdapter
from koe.db.models import Prospect, AgentRun


@pytest.mark.asyncio
async def test_run_inserts_prospects(db_session):
    icp_id = "test-icp-1"
    agent = ProspectingAgent(
        apollo_adapter=MockApolloAdapter(),
        session=db_session,
        icp_config={
            "id": icp_id,
            "name": "Test ICP",
            "industry_filters": {"values": ["Commercial Real Estate"]},
            "revenue_band_filters": {"values": ["$10M-$50M"]},
            "geography_filters": {"values": ["Austin, TX"]},
            "role_title_filters": {"values": ["VP of Operations"]},
        },
    )
    result = await agent.run(max_results=5)
    assert result.status == "success"
    assert result.prospects_affected >= 1

    from sqlalchemy import select
    rows = (await db_session.execute(select(Prospect))).scalars().all()
    assert len(rows) >= 1
    assert all(r.pipeline_stage == "Discovered" for r in rows)

    run_rows = (await db_session.execute(select(AgentRun))).scalars().all()
    assert len(run_rows) == 1
    assert run_rows[0].agent_name == "prospecting"


@pytest.mark.asyncio
async def test_deduplication(db_session):
    icp_config = {
        "id": "test-icp-1",
        "name": "Test ICP",
        "industry_filters": {"values": ["CRE"]},
        "revenue_band_filters": {"values": ["$10M"]},
        "geography_filters": {"values": ["Austin, TX"]},
        "role_title_filters": {"values": ["VP"]},
    }
    agent = ProspectingAgent(
        apollo_adapter=MockApolloAdapter(),
        session=db_session,
        icp_config=icp_config,
    )
    await agent.run(max_results=3)
    result2 = await agent.run(max_results=3)
    assert result2.output_summary["deduped_count"] == 3
    assert result2.output_summary["inserted"] == 0

    from sqlalchemy import select, func
    count = (await db_session.execute(select(func.count(Prospect.id)))).scalar()
    assert count == 3
