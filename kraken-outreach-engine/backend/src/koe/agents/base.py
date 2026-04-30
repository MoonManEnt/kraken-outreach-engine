from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, UTC
from typing import Literal, Optional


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

    @abstractmethod
    async def run(self, *args, **kwargs) -> AgentRunResult:
        """Execute the agent. Must write an agent_runs row on completion."""
