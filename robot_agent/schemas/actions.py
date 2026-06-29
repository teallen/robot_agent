"""Action sequence schema for high-level robot skills.

The planner emits these actions, and the executor consumes them. Keeping this
contract small makes it practical to swap mock skills for ROS2 skills later.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Iterable


class ValidationError(ValueError):
    """Raised when an action plan does not match the supported skill contract."""


class SkillName(str, Enum):
    """Supported high-level robot skills for the first demo."""

    NAVIGATE_TO = "navigate_to"
    LOOK_FOR = "look_for"
    PICK = "pick"
    PLACE = "place"


REQUIRED_FIELDS: dict[SkillName, tuple[str, ...]] = {
    SkillName.NAVIGATE_TO: ("target",),
    SkillName.LOOK_FOR: ("object",),
    SkillName.PICK: ("object",),
    SkillName.PLACE: ("target",),
}


@dataclass(frozen=True)
class SkillAction:
    """A single high-level skill invocation."""

    skill: SkillName
    args: dict[str, Any]

    @classmethod
    def from_mapping(cls, raw: dict[str, Any]) -> "SkillAction":
        if not isinstance(raw, dict):
            raise ValidationError(f"Action must be an object, got {type(raw).__name__}")

        raw_skill = raw.get("skill")
        if not isinstance(raw_skill, str):
            raise ValidationError("Action is missing a string 'skill' field")

        try:
            skill = SkillName(raw_skill)
        except ValueError as exc:
            supported = ", ".join(item.value for item in SkillName)
            raise ValidationError(f"Unsupported skill '{raw_skill}'. Supported: {supported}") from exc

        args = {key: value for key, value in raw.items() if key != "skill"}
        missing = [field for field in REQUIRED_FIELDS[skill] if not _has_text(args.get(field))]
        if missing:
            raise ValidationError(
                f"Skill '{skill.value}' requires non-empty field(s): {', '.join(missing)}"
            )

        return cls(skill=skill, args=args)

    def to_dict(self) -> dict[str, Any]:
        return {"skill": self.skill.value, **self.args}


@dataclass(frozen=True)
class ActionPlan:
    """Validated sequence of high-level robot skills."""

    actions: tuple[SkillAction, ...]

    @classmethod
    def from_iterable(cls, raw_actions: Iterable[dict[str, Any]]) -> "ActionPlan":
        actions = tuple(SkillAction.from_mapping(raw) for raw in raw_actions)
        if not actions:
            raise ValidationError("Action plan must contain at least one action")
        return cls(actions=actions)

    def to_list(self) -> list[dict[str, Any]]:
        return [action.to_dict() for action in self.actions]

    def __iter__(self):
        return iter(self.actions)

    def __len__(self) -> int:
        return len(self.actions)


def _has_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())
