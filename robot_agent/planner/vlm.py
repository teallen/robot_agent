"""VLM/LLM planner boundary.

This module intentionally contains only a small protocol and adapter. Concrete
API clients can be added without changing the executor or schema layers.
"""

from __future__ import annotations

from typing import Protocol

from robot_agent.planner.base import Planner
from robot_agent.schemas import ActionPlan


class VLMClient(Protocol):
    """Client capable of returning a raw action sequence for an instruction."""

    def generate_plan(self, instruction: str) -> list[dict]:
        """Return a list of skill action dictionaries."""


class VLMPlanner(Planner):
    """Planner adapter that validates raw VLM/LLM output."""

    def __init__(self, client: VLMClient) -> None:
        self._client = client

    def plan(self, instruction: str) -> ActionPlan:
        raw_plan = self._client.generate_plan(instruction)
        return ActionPlan.from_iterable(raw_plan)
