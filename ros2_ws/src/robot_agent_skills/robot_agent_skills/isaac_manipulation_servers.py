"""Simplified Isaac pick/place Action servers for the visual demo."""

from __future__ import annotations

import time
from typing import Any

import rclpy
from rclpy.action import ActionServer
from rclpy.node import Node
from std_msgs.msg import String

from robot_agent_msgs.action import Pick, Place
from robot_agent_skills.manipulation_targets import (
    ManipulationTargets,
    find_entry,
    load_manipulation_targets,
)


class IsaacManipulationServer(Node):
    """Base node that publishes high-level scene manipulation commands."""

    def __init__(self, node_name: str) -> None:
        super().__init__(node_name)
        self.declare_parameter("targets_file", "")
        self.declare_parameter("command_topic", "")
        self.declare_parameter("publish_repetitions", 3)
        self.declare_parameter("publish_period_sec", 0.1)

        targets_file = self.get_parameter("targets_file").value
        if not targets_file:
            raise RuntimeError("Parameter 'targets_file' is required")

        self._targets = load_manipulation_targets(targets_file)
        command_topic = self.get_parameter("command_topic").value or self._targets.command_topic
        self._command_pub = self.create_publisher(String, command_topic, 10)
        self.get_logger().info(f"{node_name} ready, publishing manipulation commands to {command_topic}")

    def _publish_command(self, command: str) -> None:
        message = String()
        message.data = command
        for _ in range(int(self.get_parameter("publish_repetitions").value)):
            self._command_pub.publish(message)
            time.sleep(float(self.get_parameter("publish_period_sec").value))

    def _publish_state(self, goal_handle: Any, feedback_type: Any, state: str) -> None:
        feedback = feedback_type()
        feedback.state = state
        goal_handle.publish_feedback(feedback)


class IsaacPickServer(IsaacManipulationServer):
    """Pick Action server that attaches the configured object in Isaac."""

    def __init__(self) -> None:
        super().__init__("robot_agent_isaac_pick")
        self._server = ActionServer(self, Pick, "pick", self._execute)

    def _execute(self, goal_handle: Any) -> Pick.Result:
        object_name = goal_handle.request.object
        entry = find_entry(self._targets.objects, object_name)
        if entry is None:
            goal_handle.abort()
            return _pick_result(False, f"Unknown pick object '{object_name}'")

        self.get_logger().info(f"pick object={object_name}")
        self._publish_state(goal_handle, Pick.Feedback, f"publishing {entry.command}")
        self._publish_command(entry.command)
        goal_handle.succeed()
        return _pick_result(True, f"Picked {entry.name} in Isaac demo scene")

    def destroy_node(self) -> bool:
        self._server.destroy()
        return super().destroy_node()


class IsaacPlaceServer(IsaacManipulationServer):
    """Place Action server that moves the held object to a configured target."""

    def __init__(self) -> None:
        super().__init__("robot_agent_isaac_place")
        self._server = ActionServer(self, Place, "place", self._execute)

    def _execute(self, goal_handle: Any) -> Place.Result:
        target_name = goal_handle.request.target
        entry = find_entry(self._targets.targets, target_name)
        if entry is None:
            goal_handle.abort()
            return _place_result(False, f"Unknown place target '{target_name}'")

        self.get_logger().info(f"place target={target_name}")
        self._publish_state(goal_handle, Place.Feedback, f"publishing {entry.command}")
        self._publish_command(entry.command)
        goal_handle.succeed()
        return _place_result(True, f"Placed object at {entry.name} in Isaac demo scene")

    def destroy_node(self) -> bool:
        self._server.destroy()
        return super().destroy_node()


def pick_main() -> None:
    rclpy.init()
    node = IsaacPickServer()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


def place_main() -> None:
    rclpy.init()
    node = IsaacPlaceServer()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


def _pick_result(success: bool, message: str) -> Pick.Result:
    result = Pick.Result()
    result.success = success
    result.message = message
    return result


def _place_result(success: bool, message: str) -> Place.Result:
    result = Place.Result()
    result.success = success
    result.message = message
    return result
