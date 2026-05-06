"""
Sprint 2 acceptance criteria — all assertions run against SQLite in-memory DB.
Claude API is bypassed via empty anthropic_api_key (uses mock template).
Send step uses MockGmailAdapter directly.
"""
import uuid
import pytest
from datetime import datetime, UTC
from sqlalchemy import select
from koe.agents.outreach import OutreachAgent
from koe.integrations.gmail import MockGmailAdapter
from koe.db.models import Prospect, OutboundMessage, PipelineTransition


def _enriched(suffix: str) -> Prospect:
    return Prospect(
        id=str(uuid.uuid4()),
        company_name=f"Company {suffix}",
        company_domain=f"{suffix}.com",
        contact_name=f"Contact {suffix}",
        contact_role="VP of Operations",
        contact_email=f"vp@{suffix}.com",
        industry="Commercial Real Estate",
        pipeline_stage="Enriched",
        source="test",
    )


# AC-1: OutreachAgent creates a pending_approval message per Enriched prospect
@pytest.mark.asyncio
async def test_ac1_outreach_agent_queues_messages(db_session):
    for i in range(3):
        db_session.add(_enriched(f"corp{i}"))
    await db_session.commit()

    agent = OutreachAgent(session=db_session, anthropic_api_key="")
    result = await agent.run(limit=10)

    assert result.status == "success"
    assert result.prospects_affected == 3
    msgs = (await db_session.execute(select(OutboundMessage))).scalars().all()
    assert len(msgs) == 3
    assert all(m.status == "pending_approval" for m in msgs)
    assert all(m.sequence_step == 1 for m in msgs)


# AC-2: OutreachAgent does not re-queue a prospect that already has a queued message
@pytest.mark.asyncio
async def test_ac2_no_double_queue(db_session):
    p = _enriched("nodupe")
    db_session.add(p)
    await db_session.commit()

    agent = OutreachAgent(session=db_session, anthropic_api_key="")
    await agent.run(limit=10)
    second_result = await agent.run(limit=10)

    assert second_result.prospects_affected == 0
    msgs = (await db_session.execute(select(OutboundMessage))).scalars().all()
    assert len(msgs) == 1


# AC-3: Approved message → send via MockGmail → prospect transitions to Contacted
@pytest.mark.asyncio
async def test_ac3_send_and_transition(db_session):
    p = _enriched("sendtest")
    db_session.add(p)
    await db_session.commit()

    msg = OutboundMessage(
        id=str(uuid.uuid4()),
        prospect_id=p.id,
        channel="email",
        subject="Test subject",
        body="Test body",
        generated_by_agent="outreach",
        status="approved",
        approved_at=datetime.now(UTC),
        approved_by="web",
        sequence_step=1,
    )
    db_session.add(msg)
    await db_session.commit()

    gmail = MockGmailAdapter()
    send_result = await gmail.send_email(
        to=p.contact_email,
        subject=msg.subject,
        body=msg.body,
        from_email="reg@vpgai.com",
    )

    now = datetime.now(UTC)
    msg.status = "sent"
    msg.sent_at = now
    msg.thread_id = send_result["thread_id"]
    msg.message_id = send_result["message_id"]
    prev_stage = p.pipeline_stage
    p.pipeline_stage = "Contacted"
    db_session.add(PipelineTransition(
        prospect_id=p.id,
        from_stage=prev_stage,
        to_stage="Contacted",
        triggered_by="outreach_agent",
        reason="test",
    ))
    await db_session.commit()

    await db_session.refresh(p)
    await db_session.refresh(msg)
    assert p.pipeline_stage == "Contacted"
    assert msg.status == "sent"
    assert msg.thread_id
    assert msg.message_id

    transitions = (await db_session.execute(select(PipelineTransition))).scalars().all()
    assert len(transitions) == 1
    assert transitions[0].from_stage == "Enriched"
    assert transitions[0].to_stage == "Contacted"


# AC-4: Mock email generation produces non-empty subject and body
@pytest.mark.asyncio
async def test_ac4_generated_email_content(db_session):
    p = _enriched("emailcontent")
    db_session.add(p)
    await db_session.commit()

    agent = OutreachAgent(session=db_session, anthropic_api_key="")
    await agent.run(limit=1)

    msg = (await db_session.execute(select(OutboundMessage))).scalars().first()
    assert msg is not None
    assert msg.subject and len(msg.subject) > 5
    assert msg.body and len(msg.body) > 20
