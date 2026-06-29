from types import SimpleNamespace

from robot_agent.schemas import SkillName
from robot_agent.skills.ros2 import get_action_spec, result_to_skill_result


def test_ros2_action_specs_match_skill_contract():
    assert get_action_spec(SkillName.NAVIGATE_TO).action_name == "navigate_to"
    assert get_action_spec(SkillName.NAVIGATE_TO).goal_field == "target"
    assert get_action_spec(SkillName.LOOK_FOR).action_name == "look_for"
    assert get_action_spec(SkillName.LOOK_FOR).goal_field == "object"
    assert get_action_spec(SkillName.PICK).goal_field == "object"
    assert get_action_spec(SkillName.PLACE).goal_field == "target"


def test_ros2_result_to_skill_result_includes_visibility_data():
    result = SimpleNamespace(success=True, visible=True, message="Found red cup")

    skill_result = result_to_skill_result(SkillName.LOOK_FOR, result)

    assert skill_result.ok is True
    assert skill_result.message == "Found red cup"
    assert skill_result.data == {"visible": True}


def test_ros2_result_to_skill_result_handles_failure():
    result = SimpleNamespace(success=False, message="Navigation failed")

    skill_result = result_to_skill_result(SkillName.NAVIGATE_TO, result)

    assert skill_result.ok is False
    assert skill_result.message == "Navigation failed"
