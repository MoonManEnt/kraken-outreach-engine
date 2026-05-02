import pytest
from koe.integrations.gmail import MockGmailAdapter


@pytest.mark.asyncio
async def test_mock_returns_thread_and_message_ids():
    adapter = MockGmailAdapter()
    result = await adapter.send_email(
        to="james.johnson@apexpg.com",
        subject="AI-driven ops",
        body="Hi James, worth a call?",
        from_email="reg@vpgai.com",
    )
    assert "thread_id" in result
    assert "message_id" in result
    assert result["thread_id"]
    assert result["message_id"]


@pytest.mark.asyncio
async def test_mock_ids_are_stable_for_same_recipient():
    adapter = MockGmailAdapter()
    r1 = await adapter.send_email("a@b.com", "Subject", "Body", "me@vpg.com")
    r2 = await adapter.send_email("a@b.com", "Subject 2", "Body 2", "me@vpg.com")
    assert r1["thread_id"] == r2["thread_id"]
    assert r1["message_id"] == r2["message_id"]
