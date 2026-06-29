"""ROS2 Action backend for robot-agent skills."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from robot_agent.schemas import SkillAction, SkillName
from robot_agent.skills.base import SkillBackend, SkillResult


@dataclass(frozen=True)
class Ros2ActionSpec:
    """Mapping between a high-level skill and a ROS2 Action."""

    action_name: str
    action_type_name: str
    goal_field: str


ACTION_SPECS: dict[SkillName, Ros2ActionSpec] = {
    SkillName.NAVIGATE_TO: Ros2ActionSpec("navigate_to", "NavigateTo", "target"),
    SkillName.LOOK_FOR: Ros2ActionSpec("look_for", "LookFor", "object"),
    SkillName.PICK: Ros2ActionSpec("pick", "Pick", "object"),
    SkillName.PLACE: Ros2ActionSpec("place", "Place", "target"),
}


class Ros2SkillBackend(SkillBackend):
    """Executes skills through ROS2 Action clients."""

    def __init__(self, node_name: str = "robot_agent_skill_client", timeout_sec: float = 10.0) -> None:
        self._rclpy, action_client_type = _load_rclpy()
        self._owns_context = not self._rclpy.ok()
        if self._owns_context:
            self._rclpy.init()

        self._node = self._rclpy.create_node(node_name)
        self._action_client_type = action_client_type
        self._timeout_sec = timeout_sec
        self._clients: dict[SkillName, Any] = {}

    def execute(self, action: SkillAction) -> SkillResult:
        spec = get_action_spec(action.skill)
        action_type = _load_action_type(spec.action_type_name)
        client = self._clients.get(action.skill)
        if client is None:
            client = self._action_client_type(self._node, action_type, spec.action_name)
            self._clients[action.skill] = client

        if not client.wait_for_server(timeout_sec=self._timeout_sec):
            return SkillResult.failed(f"ROS2 action server '{spec.action_name}' is not available")

        goal = action_type.Goal()
        setattr(goal, spec.goal_field, action.args[spec.goal_field])

        send_goal_future = client.send_goal_async(goal)
        if not self._wait_for_future(send_goal_future):
            return SkillResult.failed(f"Timed out sending goal to '{spec.action_name}'")

        goal_handle = send_goal_future.result()
        if goal_handle is None or not goal_handle.accepted:
            return SkillResult.failed(f"Goal rejected by '{spec.action_name}'")

        result_future = goal_handle.get_result_async()
        if not self._wait_for_future(result_future):
            return SkillResult.failed(f"Timed out waiting for '{spec.action_name}' result")

        wrapped_result = result_future.result()
        if wrapped_result is None:
            return SkillResult.failed(f"Action '{spec.action_name}' returned no result")

        return result_to_skill_result(action.skill, wrapped_result.result)

    def close(self) -> None:
        self._node.destroy_node()
        if self._owns_context:
            self._rclpy.shutdown()

    def _wait_for_future(self, future: Any) -> bool:
        self._rclpy.spin_until_future_complete(
            self._node,
            future,
            timeout_sec=self._timeout_sec,
        )
        return future.done()


def get_action_spec(skill: SkillName) -> Ros2ActionSpec:
    try:
        return ACTION_SPECS[skill]
    except KeyError as exc:
        raise ValueError(f"Unsupported ROS2 skill '{skill.value}'") from exc


def result_to_skill_result(skill: SkillName, result: Any) -> SkillResult:
    success = bool(getattr(result, "success", False))
    message = str(getattr(result, "message", ""))
    data = None
    if skill == SkillName.LOOK_FOR:
        data = {"visible": bool(getattr(result, "visible", False))}

    if success:
        return SkillResult.succeeded(message, data=data)
    return SkillResult.failed(message or f"ROS2 skill '{skill.value}' failed", data=data)


def _load_rclpy():
    try:
        import rclpy
        from rclpy.action import ActionClient
    except ImportError as exc:
        raise RuntimeError(
            "ROS2 backend requires rclpy. Source your ROS2 environment, for example: "
            "source /opt/ros/humble/setup.bash"
        ) from exc
    return rclpy, ActionClient


def _load_action_type(action_type_name: str):
    try:
        import robot_agent_msgs.action as actions
    except ImportError as exc:
        raise RuntimeError(
            "ROS2 backend requires robot_agent_msgs. Build and source ros2_ws first."
        ) from exc
    return getattr(actions, action_type_name)
