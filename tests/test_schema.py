import pytest

from robot_agent.schemas import ActionPlan, SkillName, ValidationError


def test_action_plan_validates_supported_demo_sequence():
    plan = ActionPlan.from_iterable(
        [
            {"skill": "navigate_to", "target": "table"},
            {"skill": "look_for", "object": "red cup"},
            {"skill": "pick", "object": "red cup"},
            {"skill": "navigate_to", "target": "shelf"},
            {"skill": "place", "target": "shelf"},
        ]
    )

    assert len(plan) == 5
    assert plan.actions[0].skill == SkillName.NAVIGATE_TO
    assert plan.to_list()[1]["object"] == "red cup"


def test_action_plan_rejects_missing_required_field():
    with pytest.raises(ValidationError, match="requires non-empty"):
        ActionPlan.from_iterable([{"skill": "pick"}])


def test_action_plan_rejects_unknown_skill():
    with pytest.raises(ValidationError, match="Unsupported skill"):
        ActionPlan.from_iterable([{"skill": "dance", "target": "table"}])
