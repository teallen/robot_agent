"""Deterministic planner used for the minimal offline demo."""

from __future__ import annotations

from robot_agent.planner.base import Planner
from robot_agent.schemas import ActionPlan


class RuleBasedPlanner(Planner):
    """Maps common cup-transfer instructions to a fixed skill sequence."""

    def plan(self, instruction: str) -> ActionPlan:
        normalized = instruction.strip().lower()
        if not normalized:
            raise ValueError("Instruction must not be empty")

        object_name = _infer_object(normalized)
        source = _infer_source(normalized)
        destination = _infer_destination(normalized)

        return ActionPlan.from_iterable(
            [
                {"skill": "navigate_to", "target": source},
                {"skill": "look_for", "object": object_name},
                {"skill": "pick", "object": object_name},
                {"skill": "navigate_to", "target": destination},
                {"skill": "place", "target": destination},
            ]
        )


def _infer_object(text: str) -> str:
    if "红" in text or "red" in text:
        return "red cup"
    if "杯" in text or "cup" in text:
        return "cup"
    return "target object"


def _infer_source(text: str) -> str:
    if "桌" in text or "table" in text:
        return "table"
    return "source"


def _infer_destination(text: str) -> str:
    if "架" in text or "shelf" in text:
        return "shelf"
    if "箱" in text or "box" in text:
        return "box"
    return "destination"
