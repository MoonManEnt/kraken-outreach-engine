import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, UTC
from typing import Literal, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from koe.db.models import AgentRun


@dataclass
class AgentRunResult:
    agent_name: str
    trigger_source: str
    status: Literal["success", "partial", "error"]
    input_payload: dict = field(default_factory=dict)
    output_summary: dict = field(default_factory=dict)
    prospects_affected: int = 0
    error_message: Optional[str] = None
    duration_ms: Optional[int] = None
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: Optional[datetime] = None


class BaseAgent(ABC):
    name: str
    _session: AsyncSession  # concrete subclasses must set this in __init__

    @abstractmethod
    async def run(self, *args, **kwargs) -> AgentRunResult:
        """Execute the agent. Must write an agent_runs row on completion."""

    async def _write_run_log(self, result: "AgentRunResult") -> None:
        self._session.add(AgentRun(
            id=str(uuid.uuid4()),
            agent_name=result.agent_name,
            trigger_source=result.trigger_source,
            input_payload=result.input_payload,
            output_summary=result.output_summary,
            prospects_affected=result.prospects_affected,
            status=result.status,
            error_message=result.error_message,
            duration_ms=result.duration_ms,
            started_at=result.started_at,
            completed_at=result.completed_at,
        ))
        await self._session.commit()
