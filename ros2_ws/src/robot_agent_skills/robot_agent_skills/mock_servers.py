"""Mock ROS2 Action servers for robot-agent skills."""

from __future__ import annotations

import time

import rclpy
from rclpy.action import ActionServer
from rclpy.node import Node

from robot_agent_msgs.action import LookFor, NavigateTo, Pick, Place


class MockSkillServers(Node):
    """Provides deterministic mock skill actions for integration testing."""

    def __init__(
        self,
        include_navigation: bool = True,
        include_look_for: bool = True,
        include_pick: bool = True,
        include_place: bool = True,
    ) -> None:
        super().__init__("robot_agent_mock_skills")
        self._servers = []
        if include_navigation:
            self._servers.append(ActionServer(self, NavigateTo, "navigate_to", self._navigate_to))
        if include_look_for:
            self._servers.append(ActionServer(self, LookFor, "look_for", self._look_for))
        if include_pick:
            self._servers.append(ActionServer(self, Pick, "pick", self._pick))
        if include_place:
            self._servers.append(ActionServer(self, Place, "place", self._place))
        self.get_logger().info("Robot-agent mock skill action servers are ready.")

    def _navigate_to(self, goal_handle):
        target = goal_handle.request.target
        self.get_logger().info(f"navigate_to target={target}")
        self._publish_state(goal_handle, NavigateTo.Feedback, f"navigating to {target}")
        time.sleep(0.1)
        goal_handle.succeed()

        result = NavigateTo.Result()
        result.success = True
        result.message = f"Navigated to {target}"
        return result

    def _look_for(self, goal_handle):
        object_name = goal_handle.request.object
        self.get_logger().info(f"look_for object={object_name}")
        self._publish_state(goal_handle, LookFor.Feedback, f"looking for {object_name}")
        time.sleep(0.1)
        goal_handle.succeed()

        result = LookFor.Result()
        result.success = True
        result.visible = True
        result.message = f"Found {object_name}"
        return result

    def _pick(self, goal_handle):
        object_name = goal_handle.request.object
        self.get_logger().info(f"pick object={object_name}")
        self._publish_state(goal_handle, Pick.Feedback, f"picking {object_name}")
        time.sleep(0.1)
        goal_handle.succeed()

        result = Pick.Result()
        result.success = True
        result.message = f"Picked {object_name}"
        return result

    def _place(self, goal_handle):
        target = goal_handle.request.target
        self.get_logger().info(f"place target={target}")
        self._publish_state(goal_handle, Place.Feedback, f"placing at {target}")
        time.sleep(0.1)
        goal_handle.succeed()

        result = Place.Result()
        result.success = True
        result.message = f"Placed object at {target}"
        return result

    @staticmethod
    def _publish_state(goal_handle, feedback_type, state: str) -> None:
        feedback = feedback_type()
        feedback.state = state
        goal_handle.publish_feedback(feedback)

    def destroy_node(self) -> bool:
        for server in self._servers:
            server.destroy()
        return super().destroy_node()


def main() -> None:
    rclpy.init()
    node = MockSkillServers()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


def non_navigation_main() -> None:
    rclpy.init()
    node = MockSkillServers(include_navigation=False)
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


def look_for_only_main() -> None:
    rclpy.init()
    node = MockSkillServers(include_navigation=False, include_pick=False, include_place=False)
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
