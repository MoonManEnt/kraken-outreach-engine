import os
import pytest
from koe.config import KOESettings


def test_defaults():
    s = KOESettings(
        database_url="postgresql+asyncpg://x:x@localhost/x",
        redis_url="redis://localhost:6379/0",
        anthropic_api_key="sk-test",
    )
    assert s.prospecting_provider == "apollo"
    assert s.email_sender == "gmail"
    assert s.outreach_require_approval is True
    assert s.orchestration_backend == "celery"
    assert s.ghl_sync_mode == "push_only"
    assert s.mock_integrations is False
    assert s.max_first_touch_sends_per_day == 50


def test_mock_mode_override(monkeypatch):
    monkeypatch.setenv("MOCK_INTEGRATIONS", "true")
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://x:x@localhost/x")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    s = KOESettings()
    assert s.mock_integrations is True


def test_reply_categories_json_parse(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://x:x@localhost/x")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("REPLY_AUTOREPLY_CATEGORIES", '["ooo","unsubscribe","wrong_person"]')
    s = KOESettings()
    assert s.reply_autoreply_categories == ["ooo", "unsubscribe", "wrong_person"]
