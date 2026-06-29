"""Mock skill backend for local development and tests."""

from __future__ import annotations

from robot_agent.schemas import SkillAction, SkillName
from robot_agent.skills.base import SkillBackend, SkillResult


class MockSkillBackend(SkillBackend):
    """Pretends to execute robot skills and records calls for inspection."""

    def __init__(self, fail_on: set[SkillName] | None = None) -> None:
        self.fail_on = fail_on or set()
        self.calls: list[SkillAction] = []

    def execute(self, action: SkillAction) -> SkillResult:
        self.calls.append(action)

        if action.skill in self.fail_on:
            return SkillResult.failed(
                f"Mock skill '{action.skill.value}' failed",
                data=action.to_dict(),
            )

        if action.skill == SkillName.NAVIGATE_TO:
            return SkillResult.succeeded(f"Navigated to {action.args['target']}")
        if action.skill == SkillName.LOOK_FOR:
            return SkillResult.succeeded(
                f"Found {action.args['object']}",
                data={"visible": True},
            )
        if action.skill == SkillName.PICK:
            return SkillResult.succeeded(f"Picked {action.args['object']}")
        if action.skill == SkillName.PLACE:
            return SkillResult.succeeded(f"Placed object at {action.args['target']}")

        return SkillResult.failed(f"Unhandled skill '{action.skill.value}'")
