import uuid
import pytest
from koe.agents.enrichment import EnrichmentAgent
from koe.integrations.hunter import MockHunterAdapter
from koe.db.models import Prospect, AgentRun
from sqlalchemy import select


@pytest.mark.asyncio
async def test_enriches_discovered_prospect(db_session):
    p = Prospect(
        id=str(uuid.uuid4()),
        company_name="Apex Property Group",
        company_domain="apexpg.com",
        contact_name="James Johnson",
        contact_email="james.johnson@apexpg.com",
        pipeline_stage="Discovered",
        source="apollo_mock",
    )
    db_session.add(p)
    await db_session.commit()

    agent = EnrichmentAgent(
        hunter_adapter=MockHunterAdapter(),
        session=db_session,
        disqualification_rules={"banned_domains": ["spam.com"], "min_email_score": 30},
    )
    result = await agent.enrich_prospect(prospect_id=p.id)
    assert result.status == "success"

    await db_session.refresh(p)
    assert p.pipeline_stage == "Enriched"
    assert p.contact_email_verified in (True, False)

    run_rows = (await db_session.execute(select(AgentRun))).scalars().all()
    assert len(run_rows) == 1


@pytest.mark.asyncio
async def test_flags_banned_domain(db_session):
    p = Prospect(
        id=str(uuid.uuid4()),
        company_name="Spam Co",
        company_domain="spam.com",
        contact_name="Bad Actor",
        contact_email="bad@spam.com",
        pipeline_stage="Discovered",
        source="apollo_mock",
    )
    db_session.add(p)
    await db_session.commit()

    agent = EnrichmentAgent(
        hunter_adapter=MockHunterAdapter(),
        session=db_session,
        disqualification_rules={"banned_domains": ["spam.com"], "min_email_score": 30},
    )
    await agent.enrich_prospect(prospect_id=p.id)
    await db_session.refresh(p)

    assert p.pipeline_stage == "Discovered"
    assert p.disqualification_flags is not None
    assert "banned_domain" in p.disqualification_flags
