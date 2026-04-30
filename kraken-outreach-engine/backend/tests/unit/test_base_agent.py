import pytest
from datetime import datetime, UTC
from koe.agents.base import AgentRunResult, BaseAgent


def test_agent_run_result_defaults():
    result = AgentRunResult(
        agent_name="test_agent",
        trigger_source="manual",
        status="success",
    )
    assert result.input_payload == {}
    assert result.output_summary == {}
    assert result.prospects_affected == 0
    assert result.error_message is None
    assert result.duration_ms is None
    assert result.completed_at is None
    assert result.started_at.tzinfo is not None  # timezone-aware


def test_base_agent_is_abstract():
    with pytest.raises(TypeError):
        BaseAgent()


def test_concrete_agent_must_implement_run():
    class NoRunAgent(BaseAgent):
        name = "no_run"
    with pytest.raises(TypeError):
        NoRunAgent()
