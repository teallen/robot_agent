"""External ROS2-to-Isaac socket bridge for the visual demo."""

from __future__ import annotations

import json
import math
import socket
from dataclasses import dataclass

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from std_msgs.msg import String

from robot_agent_skills.manipulation_targets import load_manipulation_targets

CUP_INITIAL_POSITION = (1.6, 0.0, 0.9)
GRIPPER_OFFSET = (0.62, 0.0, 0.72)


@dataclass
class Pose2D:
    x: float = 0.0
    y: float = 0.0
    yaw: float = 0.0


class IsaacSceneSocketBridge(Node):
    """Publishes /odom and streams scene poses to Isaac over TCP."""

    def __init__(self) -> None:
        super().__init__("robot_agent_isaac_scene_socket_bridge")
        self.declare_parameter("socket_host", "127.0.0.1")
        self.declare_parameter("socket_port", 8765)
        self.declare_parameter("cmd_vel_topic", "/cmd_vel")
        self.declare_parameter("odom_topic", "/odom")
        self.declare_parameter("manipulation_command_topic", "/robot_agent/manipulation_command")
        self.declare_parameter("manipulation_targets_file", "")
        self.declare_parameter("update_rate_hz", 30.0)

        self._socket_host = str(self.get_parameter("socket_host").value)
        self._socket_port = int(self.get_parameter("socket_port").value)
        self._pose = Pose2D()
        self._linear_speed = 0.0
        self._angular_speed = 0.0
        self._holding_cup = False
        self._cup_position = CUP_INITIAL_POSITION
        self._socket: socket.socket | None = None
        self._reported_socket_failure = False
        self._last_time = self.get_clock().now()

        self._place_positions = self._load_place_positions()
        self._cmd_sub = self.create_subscription(
            Twist,
            str(self.get_parameter("cmd_vel_topic").value),
            self._on_cmd_vel,
            10,
        )
        self._command_sub = self.create_subscription(
            String,
            str(self.get_parameter("manipulation_command_topic").value),
            self._on_manipulation_command,
            10,
        )
        self._odom_pub = self.create_publisher(Odometry, str(self.get_parameter("odom_topic").value), 10)

        update_rate_hz = float(self.get_parameter("update_rate_hz").value)
        self._timer = self.create_timer(1.0 / update_rate_hz, self._update)
        self.get_logger().info(
            "External Isaac scene socket bridge ready: "
            f"{self._socket_host}:{self._socket_port}, "
            f"odom={self.get_parameter('odom_topic').value}, "
            f"cmd_vel={self.get_parameter('cmd_vel_topic').value}"
        )

    def _load_place_positions(self) -> dict[str, tuple[float, float, float]]:
        targets_file = str(self.get_parameter("manipulation_targets_file").value)
        if not targets_file:
            return {"shelf": (-1.4, 0.8, 1.25)}

        targets = load_manipulation_targets(targets_file)
        positions: dict[str, tuple[float, float, float]] = {}
        for name, entry in targets.targets.items():
            fields = entry.fields
            positions[name] = (
                float(fields.get("place_x", -1.4)),
                float(fields.get("place_y", 0.8)),
                float(fields.get("place_z", 1.25)),
            )
        return positions

    def _on_cmd_vel(self, msg: Twist) -> None:
        self._linear_speed = float(msg.linear.x)
        self._angular_speed = float(msg.angular.z)

    def _on_manipulation_command(self, msg: String) -> None:
        command, _, value = msg.data.partition(":")
        command = command.strip().casefold()
        value = _normalize_name(value)

        if command == "pick" and value in {"red cup", "red_cup"}:
            self._holding_cup = True
            self.get_logger().info("Scene bridge attached red cup to gripper.")
            return

        if command == "place":
            self._holding_cup = False
            self._cup_position = self._place_positions.get(value, self._cup_position)
            self.get_logger().info(f"Scene bridge placed object at {value}.")
            return

        self.get_logger().warn(f"Ignoring unknown manipulation command: {msg.data}")

    def _update(self) -> None:
        now = self.get_clock().now()
        dt = max(0.0, (now - self._last_time).nanoseconds / 1_000_000_000.0)
        self._last_time = now

        self._pose.yaw = _normalize_angle(self._pose.yaw + self._angular_speed * dt)
        self._pose.x += math.cos(self._pose.yaw) * self._linear_speed * dt
        self._pose.y += math.sin(self._pose.yaw) * self._linear_speed * dt

        if self._holding_cup:
            self._cup_position = _body_to_world(self._pose, GRIPPER_OFFSET)

        self._publish_odom()
        self._send_scene_state()

    def _publish_odom(self) -> None:
        odom = Odometry()
        odom.header.stamp = self.get_clock().now().to_msg()
        odom.header.frame_id = "odom"
        odom.child_frame_id = "base_link"
        odom.pose.pose.position.x = self._pose.x
        odom.pose.pose.position.y = self._pose.y
        odom.pose.pose.position.z = 0.0
        quat = _yaw_to_quat(self._pose.yaw)
        odom.pose.pose.orientation.w = quat[0]
        odom.pose.pose.orientation.x = quat[1]
        odom.pose.pose.orientation.y = quat[2]
        odom.pose.pose.orientation.z = quat[3]
        odom.twist.twist.linear.x = self._linear_speed
        odom.twist.twist.angular.z = self._angular_speed
        self._odom_pub.publish(odom)

    def _send_scene_state(self) -> None:
        payload = {
            "robot": {"x": self._pose.x, "y": self._pose.y, "yaw": self._pose.yaw},
            "holding_cup": self._holding_cup,
            "cup": {
                "x": self._cup_position[0],
                "y": self._cup_position[1],
                "z": self._cup_position[2],
            },
        }
        message = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")

        if self._socket is None:
            self._connect_socket()
        if self._socket is None:
            return

        try:
            self._socket.sendall(message)
        except OSError as error:
            self.get_logger().warn(f"Lost Isaac socket connection: {error}")
            self._close_socket()

    def _connect_socket(self) -> None:
        try:
            self._socket = socket.create_connection((self._socket_host, self._socket_port), timeout=0.05)
            self._reported_socket_failure = False
            self.get_logger().info(f"Connected to Isaac socket scene bridge at {self._socket_host}:{self._socket_port}")
        except OSError as error:
            self._socket = None
            if not self._reported_socket_failure:
                self.get_logger().warn(f"Waiting for Isaac socket scene bridge: {error}")
                self._reported_socket_failure = True

    def _close_socket(self) -> None:
        if self._socket is not None:
            self._socket.close()
            self._socket = None

    def destroy_node(self) -> bool:
        self._close_socket()
        return super().destroy_node()


def main() -> None:
    rclpy.init()
    node = IsaacSceneSocketBridge()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


def _body_to_world(pose: Pose2D, offset: tuple[float, float, float]) -> tuple[float, float, float]:
    offset_x, offset_y, offset_z = offset
    cos_yaw = math.cos(pose.yaw)
    sin_yaw = math.sin(pose.yaw)
    return (
        pose.x + cos_yaw * offset_x - sin_yaw * offset_y,
        pose.y + sin_yaw * offset_x + cos_yaw * offset_y,
        offset_z,
    )


def _yaw_to_quat(yaw: float) -> tuple[float, float, float, float]:
    half_yaw = 0.5 * yaw
    return (math.cos(half_yaw), 0.0, 0.0, math.sin(half_yaw))


def _normalize_angle(angle: float) -> float:
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle


def _normalize_name(name: str) -> str:
    return " ".join(name.replace("_", " ").casefold().split())
