from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LLMRequestContext:
    """Who triggered the HTTP path and which agent/task is invoking the model."""

    actor_type: str
    principal_id: str
    acting_agent_role: str
    task: str
    turn_index: int = 0
