import uuid
import pytest
from sqlalchemy import select
from koe.agents.outreach import OutreachAgent
from koe.db.models import Prospect, OutboundMessage


def _enriched(domain: str = "apexpg.com") -> Prospect:
    return Prospect(
        id=str(uuid.uuid4()),
        company_name="Apex Property Group",
        company_domain=domain,
        contact_name="James Johnson",
        contact_role="VP of Operations",
        contact_email=f"james@{domain}",
        industry="Commercial Real Estate",
        pipeline_stage="Enriched",
        source="apollo_mock",
    )


@pytest.mark.asyncio
async def test_run_creates_pending_messages(db_session):
    db_session.add(_enriched())
    await db_session.commit()

    agent = OutreachAgent(session=db_session, anthropic_api_key="")
    result = await agent.run(limit=10)

    assert result.status == "success"
    assert result.prospects_affected == 1

    msgs = (await db_session.execute(select(OutboundMessage))).scalars().all()
    assert len(msgs) == 1
    assert msgs[0].status == "pending_approval"
    assert msgs[0].channel == "email"
    assert msgs[0].sequence_step == 1
    assert msgs[0].subject
    assert msgs[0].body


@pytest.mark.asyncio
async def test_run_skips_prospect_with_existing_pending_message(db_session):
    p = _enriched("summitrp.com")
    db_session.add(p)
    await db_session.commit()

    db_session.add(OutboundMessage(
        id=str(uuid.uuid4()),
        prospect_id=p.id,
        channel="email",
        body="Already queued.",
        generated_by_agent="outreach",
        status="pending_approval",
    ))
    await db_session.commit()

    agent = OutreachAgent(session=db_session, anthropic_api_key="")
    result = await agent.run(limit=10)

    assert result.prospects_affected == 0
    assert len((await db_session.execute(select(OutboundMessage))).scalars().all()) == 1


@pytest.mark.asyncio
async def test_run_skips_prospect_with_sent_message(db_session):
    p = _enriched("cornerstonefm.com")
    db_session.add(p)
    await db_session.commit()

    db_session.add(OutboundMessage(
        id=str(uuid.uuid4()),
        prospect_id=p.id,
        channel="email",
        body="Already sent.",
        generated_by_agent="outreach",
        status="sent",
    ))
    await db_session.commit()

    agent = OutreachAgent(session=db_session, anthropic_api_key="")
    result = await agent.run(limit=10)

    assert result.prospects_affected == 0


@pytest.mark.asyncio
async def test_run_ignores_non_enriched(db_session):
    p = _enriched("discovered.com")
    p.pipeline_stage = "Discovered"
    db_session.add(p)
    await db_session.commit()

    agent = OutreachAgent(session=db_session, anthropic_api_key="")
    result = await agent.run(limit=10)

    assert result.prospects_affected == 0
    assert len((await db_session.execute(select(OutboundMessage))).scalars().all()) == 0


@pytest.mark.asyncio
async def test_run_respects_limit(db_session):
    for i in range(5):
        db_session.add(_enriched(f"company{i}.com"))
    await db_session.commit()

    agent = OutreachAgent(session=db_session, anthropic_api_key="")
    result = await agent.run(limit=3)

    assert result.prospects_affected == 3
    assert len((await db_session.execute(select(OutboundMessage))).scalars().all()) == 3
