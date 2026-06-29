"""Planner interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from robot_agent.schemas import ActionPlan


class Planner(ABC):
    """Converts a user task into a validated action plan."""

    @abstractmethod
    def plan(self, instruction: str) -> ActionPlan:
        """Create a skill-level plan for the given natural-language instruction."""
