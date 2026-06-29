from pathlib import Path
import sys


ROS2_SKILLS_SRC = (
    Path(__file__).resolve().parents[1] / "ros2_ws" / "src" / "robot_agent_skills"
)
sys.path.insert(0, str(ROS2_SKILLS_SRC))

from robot_agent_skills.semantic_targets import load_semantic_targets  # noqa: E402


def test_load_semantic_targets_from_isaac_config():
    config_path = Path(__file__).resolve().parents[1]
    config_path = config_path / "sim" / "isaac" / "config" / "semantic_targets.yaml"

    targets = load_semantic_targets(config_path)

    assert set(targets) == {"table", "shelf"}
    assert targets["table"].x == 1.4
    assert targets["shelf"].yaw == 1.57
