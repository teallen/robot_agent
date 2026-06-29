"""NavigateTo Action server for a simple Isaac Sim differential-drive robot."""

from __future__ import annotations

import math
import time

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.action import ActionServer
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node

from robot_agent_msgs.action import NavigateTo
from robot_agent_skills.semantic_targets import SemanticTarget, load_semantic_targets


class IsaacNavigateToServer(Node):
    """Drives a simple robot toward semantic targets using /odom and /cmd_vel."""

    def __init__(self) -> None:
        super().__init__("robot_agent_isaac_navigate_to")
        self.declare_parameter("targets_file", "")
        self.declare_parameter("cmd_vel_topic", "/cmd_vel")
        self.declare_parameter("odom_topic", "/odom")
        self.declare_parameter("goal_tolerance", 0.2)
        self.declare_parameter("yaw_tolerance", 0.25)
        self.declare_parameter("max_linear_speed", 0.35)
        self.declare_parameter("max_angular_speed", 0.9)
        self.declare_parameter("linear_gain", 0.8)
        self.declare_parameter("angular_gain", 1.8)
        self.declare_parameter("control_rate_hz", 10.0)
        self.declare_parameter("timeout_sec", 60.0)

        targets_file = self.get_parameter("targets_file").value
        if not targets_file:
            raise RuntimeError("Parameter 'targets_file' is required")
        self._targets = load_semantic_targets(targets_file)

        self._callback_group = ReentrantCallbackGroup()
        self._latest_odom: Odometry | None = None
        self._cmd_pub = self.create_publisher(
            Twist,
            self.get_parameter("cmd_vel_topic").value,
            10,
        )
        self.create_subscription(
            Odometry,
            self.get_parameter("odom_topic").value,
            self._on_odom,
            10,
            callback_group=self._callback_group,
        )
        self._server = ActionServer(
            self,
            NavigateTo,
            "navigate_to",
            self._execute,
            callback_group=self._callback_group,
        )
        self.get_logger().info(
            "Isaac NavigateTo server ready with targets: "
            + ", ".join(sorted(self._targets.keys()))
        )

    def _on_odom(self, msg: Odometry) -> None:
        self._latest_odom = msg

    def _execute(self, goal_handle):
        target_name = goal_handle.request.target
        target = self._targets.get(target_name)
        if target is None:
            goal_handle.abort()
            return self._result(False, f"Unknown semantic target '{target_name}'")

        self.get_logger().info(f"navigate_to target={target_name}")
        started_at = time.monotonic()
        timeout_sec = float(self.get_parameter("timeout_sec").value)
        period_sec = 1.0 / float(self.get_parameter("control_rate_hz").value)

        while rclpy.ok():
            if goal_handle.is_cancel_requested:
                self._stop_robot()
                goal_handle.canceled()
                return self._result(False, f"Navigation to {target_name} canceled")

            if time.monotonic() - started_at > timeout_sec:
                self._stop_robot()
                goal_handle.abort()
                return self._result(False, f"Timed out navigating to {target_name}")

            if self._latest_odom is None:
                self._publish_feedback(goal_handle, "waiting for odom")
                time.sleep(period_sec)
                continue

            distance, yaw_error = self._control_toward(target)
            self._publish_feedback(
                goal_handle,
                f"distance={distance:.2f}, yaw_error={yaw_error:.2f}",
            )

            if self._is_goal_reached(distance, yaw_error):
                self._stop_robot()
                goal_handle.succeed()
                return self._result(True, f"Navigated to {target_name}")

            time.sleep(period_sec)

        self._stop_robot()
        goal_handle.abort()
        return self._result(False, "ROS2 context stopped")

    def _control_toward(self, target: SemanticTarget) -> tuple[float, float]:
        odom = self._latest_odom
        assert odom is not None

        position = odom.pose.pose.position
        yaw = _yaw_from_quaternion(odom.pose.pose.orientation)
        dx = target.x - position.x
        dy = target.y - position.y
        distance = math.hypot(dx, dy)

        desired_heading = math.atan2(dy, dx)
        heading_error = _normalize_angle(desired_heading - yaw)
        final_yaw_error = _normalize_angle(target.yaw - yaw)
        yaw_error = heading_error if distance > self._goal_tolerance() else final_yaw_error

        twist = Twist()
        if distance > self._goal_tolerance():
            twist.linear.x = _clamp(
                self._linear_gain() * distance,
                -self._max_linear_speed(),
                self._max_linear_speed(),
            )
        twist.angular.z = _clamp(
            self._angular_gain() * yaw_error,
            -self._max_angular_speed(),
            self._max_angular_speed(),
        )
        self._cmd_pub.publish(twist)
        return distance, final_yaw_error

    def _is_goal_reached(self, distance: float, yaw_error: float) -> bool:
        return distance <= self._goal_tolerance() and abs(yaw_error) <= self._yaw_tolerance()

    def _stop_robot(self) -> None:
        self._cmd_pub.publish(Twist())

    @staticmethod
    def _publish_feedback(goal_handle, state: str) -> None:
        feedback = NavigateTo.Feedback()
        feedback.state = state
        goal_handle.publish_feedback(feedback)

    @staticmethod
    def _result(success: bool, message: str) -> NavigateTo.Result:
        result = NavigateTo.Result()
        result.success = success
        result.message = message
        return result

    def _goal_tolerance(self) -> float:
        return float(self.get_parameter("goal_tolerance").value)

    def _yaw_tolerance(self) -> float:
        return float(self.get_parameter("yaw_tolerance").value)

    def _linear_gain(self) -> float:
        return float(self.get_parameter("linear_gain").value)

    def _angular_gain(self) -> float:
        return float(self.get_parameter("angular_gain").value)

    def _max_linear_speed(self) -> float:
        return float(self.get_parameter("max_linear_speed").value)

    def _max_angular_speed(self) -> float:
        return float(self.get_parameter("max_angular_speed").value)

    def destroy_node(self) -> bool:
        self._server.destroy()
        return super().destroy_node()


def _yaw_from_quaternion(quaternion) -> float:
    siny_cosp = 2.0 * (quaternion.w * quaternion.z + quaternion.x * quaternion.y)
    cosy_cosp = 1.0 - 2.0 * (quaternion.y * quaternion.y + quaternion.z * quaternion.z)
    return math.atan2(siny_cosp, cosy_cosp)


def _normalize_angle(angle: float) -> float:
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle


def _clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def main() -> None:
    rclpy.init()
    node = IsaacNavigateToServer()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    finally:
        executor.shutdown()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
