"""Skill backend interface used by the executor."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Protocol

from robot_agent.schemas import SkillAction


class SkillStatus(str, Enum):
    """Result status for one skill invocation."""

    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass(frozen=True)
class SkillResult:
    """Execution result for a single skill."""

    status: SkillStatus
    message: str
    data: dict | None = None

    @property
    def ok(self) -> bool:
        return self.status == SkillStatus.SUCCEEDED

    @classmethod
    def succeeded(cls, message: str, data: dict | None = None) -> "SkillResult":
        return cls(status=SkillStatus.SUCCEEDED, message=message, data=data)

    @classmethod
    def failed(cls, message: str, data: dict | None = None) -> "SkillResult":
        return cls(status=SkillStatus.FAILED, message=message, data=data)


class SkillBackend(Protocol):
    """Backend that can execute high-level skill actions."""

    def execute(self, action: SkillAction) -> SkillResult:
        """Run one skill action and return its result."""
