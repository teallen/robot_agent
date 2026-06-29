"""Sequential skill executor."""

from __future__ import annotations

from dataclasses import dataclass

from robot_agent.schemas import ActionPlan, SkillAction
from robot_agent.skills import SkillBackend, SkillResult


@dataclass(frozen=True)
class ExecutionStep:
    """Recorded result for one action in a plan."""

    index: int
    action: SkillAction
    result: SkillResult

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "action": self.action.to_dict(),
            "status": self.result.status.value,
            "message": self.result.message,
            "data": self.result.data,
        }


@dataclass(frozen=True)
class ExecutionReport:
    """Full execution report for a plan."""

    steps: tuple[ExecutionStep, ...]

    @property
    def ok(self) -> bool:
        return all(step.result.ok for step in self.steps)

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "steps": [step.to_dict() for step in self.steps],
        }


class SkillExecutor:
    """Executes a plan step by step and stops on first failure."""

    def __init__(self, backend: SkillBackend) -> None:
        self._backend = backend

    def execute(self, plan: ActionPlan) -> ExecutionReport:
        steps: list[ExecutionStep] = []
        for index, action in enumerate(plan, start=1):
            result = self._backend.execute(action)
            steps.append(ExecutionStep(index=index, action=action, result=result))
            if not result.ok:
                break
        return ExecutionReport(steps=tuple(steps))
