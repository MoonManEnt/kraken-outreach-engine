import os
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")

import uuid
import pytest
from datetime import datetime, UTC
from koe.config import KOESettings
from koe.db.models import Prospect, OutboundMessage
from koe.orchestration.tasks import _send_approved_async


def _enriched(domain: str = "cap-test.com") -> Prospect:
    return Prospect(
        id=str(uuid.uuid4()),
        company_name="Cap Test Corp",
        company_domain=domain,
        contact_name="Dana Hill",
        contact_role="VP Operations",
        contact_email=f"dana@{domain}",
        industry="Commercial Real Estate",
        pipeline_stage="Enriched",
        source="test",
    )


def _mock_cfg(**overrides) -> KOESettings:
    return KOESettings(
        database_url="sqlite+aiosqlite:///:memory:",
        redis_url="redis://localhost:6379/0",
        mock_integrations=True,
        **overrides,
    )


@pytest.mark.asyncio
async def test_daily_cap_prevents_send(db_session, monkeypatch):
    monkeypatch.setattr("koe.orchestration.tasks.get_settings", lambda: _mock_cfg())

    p = _enriched()
    db_session.add(p)
    await db_session.commit()

    today = datetime.now(UTC)
    for i in range(50):
        db_session.add(OutboundMessage(
            id=str(uuid.uuid4()),
            prospect_id=p.id,
            channel="email",
            body=f"Sent {i}",
            generated_by_agent="outreach",
            status="sent",
            sent_at=today,
        ))
    await db_session.commit()

    msg = OutboundMessage(
        id=str(uuid.uuid4()),
        prospect_id=p.id,
        channel="email",
        subject="Cap test",
        body="Should not send.",
        generated_by_agent="outreach",
        status="approved",
    )
    db_session.add(msg)
    await db_session.commit()
    msg_id = msg.id

    await _send_approved_async(msg_id, db_session)

    await db_session.refresh(msg)
    assert msg.status == "approved"  # capped — stays approved, not sent


@pytest.mark.asyncio
async def test_daily_cap_allows_send_under_limit(db_session, monkeypatch):
    monkeypatch.setattr("koe.orchestration.tasks.get_settings", lambda: _mock_cfg())

    p = _enriched("under-cap.com")
    db_session.add(p)
    await db_session.commit()

    msg = OutboundMessage(
        id=str(uuid.uuid4()),
        prospect_id=p.id,
        channel="email",
        subject="First touch",
        body="Hello from VPG.",
        generated_by_agent="outreach",
        status="approved",
    )
    db_session.add(msg)
    await db_session.commit()
    msg_id = msg.id

    await _send_approved_async(msg_id, db_session)

    await db_session.refresh(msg)
    assert msg.status == "sent"
    assert msg.sent_at is not None
    assert msg.thread_id is not None

    await db_session.refresh(p)
    assert p.pipeline_stage == "Contacted"
