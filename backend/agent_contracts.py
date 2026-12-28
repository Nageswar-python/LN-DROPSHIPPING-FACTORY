from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


@dataclass
class AgentTask:
    task_id: str
    assigned_to: str
    instruction: str
    input_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResult:
    task_id: str
    agent_name: str
    status: str
    summary: str
    data: dict[str, Any] = field(default_factory=dict)
    requires_approval: bool = False
    approval_reason: str | None = None
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


def create_task(
    assigned_to: str,
    instruction: str,
    input_data: dict[str, Any] | None = None
) -> AgentTask:
    return AgentTask(
        task_id=str(uuid4()),
        assigned_to=assigned_to,
        instruction=instruction,
        input_data=input_data or {}
    )
