"""Create and run a minimal Isaac Sim cup-to-shelf scene.

Run this script with Isaac Sim's Python environment. It creates simple geometry
for a demonstrable hybrid-control milestone: a ground plane, table, red cup,
shelf, and a lightweight mobile manipulator visualization.

The script also runs a small socket server. A ROS2 Humble node runs outside the
Isaac process, integrates /cmd_vel into /odom, and streams robot/cup poses to
this socket. Keeping rclpy outside Isaac avoids Python-version conflicts between
Isaac Sim 6 and ROS2 Humble.
"""

from __future__ import annotations

import json
import math
import socket
import time
from pathlib import Path
from typing import Any

TABLE_POSITION = (1.6, 0.0, 0.4)
CUP_INITIAL_POSITION = (1.6, 0.0, 0.9)
SHELF_POSITION = (-1.4, 0.8, 0.6)
SHELF_PLACE_POSITION = (-1.4, 0.8, 1.25)
ROBOT_INITIAL_POSE = (0.0, 0.0, 0.0)
SOCKET_HOST = "127.0.0.1"
SOCKET_PORT = 8765


class IsaacColor(tuple):
    """Tuple-compatible RGB color with the tolist() method Isaac Sim 6 expects."""

    def tolist(self) -> list[float]:
        return list(self)


class SceneSocketBridge:
    """Socket receiver that applies externally simulated state to the scene."""

    def __init__(
        self,
        robot_parts: dict[str, Any],
        red_cup: Any,
        host: str = SOCKET_HOST,
        port: int = SOCKET_PORT,
    ) -> None:
        self._robot_parts = robot_parts
        self._red_cup = red_cup
        self._x, self._y, self._yaw = ROBOT_INITIAL_POSE
        self._clients: dict[socket.socket, bytes] = {}
        self._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server.bind((host, port))
        self._server.listen()
        self._server.setblocking(False)
        print(f"Isaac socket scene bridge ready on {host}:{port}")

    def update(self) -> None:
        self._accept_clients()
        self._read_client_messages()
        self._update_robot_geometry()

    def shutdown(self) -> None:
        for client in list(self._clients):
            client.close()
        self._server.close()

    def _accept_clients(self) -> None:
        while True:
            try:
                client, address = self._server.accept()
            except BlockingIOError:
                return
            client.setblocking(False)
            self._clients[client] = b""
            print(f"Isaac socket scene bridge connected: {address[0]}:{address[1]}")

    def _read_client_messages(self) -> None:
        for client in list(self._clients):
            try:
                chunk = client.recv(65536)
            except BlockingIOError:
                continue
            except OSError:
                self._drop_client(client)
                continue

            if not chunk:
                self._drop_client(client)
                continue

            buffer = self._clients[client] + chunk
            lines = buffer.split(b"\n")
            self._clients[client] = lines.pop()
            for line in lines:
                if line.strip():
                    self._apply_message(line)

    def _apply_message(self, raw_message: bytes) -> None:
        try:
            message = json.loads(raw_message.decode("utf-8"))
        except json.JSONDecodeError as error:
            print(f"Ignoring invalid scene bridge JSON: {error}")
            return

        robot = message.get("robot")
        if isinstance(robot, dict):
            self._x = float(robot.get("x", self._x))
            self._y = float(robot.get("y", self._y))
            self._yaw = float(robot.get("yaw", self._yaw))

        cup = message.get("cup")
        if isinstance(cup, dict):
            self._red_cup.set_world_pose(
                position=(
                    float(cup.get("x", CUP_INITIAL_POSITION[0])),
                    float(cup.get("y", CUP_INITIAL_POSITION[1])),
                    float(cup.get("z", CUP_INITIAL_POSITION[2])),
                )
            )

    def _drop_client(self, client: socket.socket) -> None:
        self._clients.pop(client, None)
        client.close()
        print("Isaac socket scene bridge client disconnected")

    def _update_robot_geometry(self) -> None:
        offsets = {
            "base": (0.0, 0.0, 0.12),
            "mast": (0.12, 0.0, 0.44),
            "arm": (0.38, 0.0, 0.68),
            "gripper_left": (0.62, 0.07, 0.68),
            "gripper_right": (0.62, -0.07, 0.68),
        }
        orientation = _yaw_to_quat(self._yaw)
        for name, offset in offsets.items():
            self._robot_parts[name].set_world_pose(
                position=_body_to_world(self._x, self._y, self._yaw, offset),
                orientation=orientation,
            )

    def _publish_odom(self) -> None:
        odom = self._Odometry()
        odom.header.stamp = self._node.get_clock().now().to_msg()
        odom.header.frame_id = "odom"
        odom.child_frame_id = "base_link"
        odom.pose.pose.position.x = self._x
        odom.pose.pose.position.y = self._y
        odom.pose.pose.position.z = 0.0
        quat = _yaw_to_quat(self._yaw)
        odom.pose.pose.orientation.w = quat[0]
        odom.pose.pose.orientation.x = quat[1]
        odom.pose.pose.orientation.y = quat[2]
        odom.pose.pose.orientation.z = quat[3]
        odom.twist.twist.linear.x = self._linear_speed
        odom.twist.twist.angular.z = self._angular_speed
        self._odom_pub.publish(odom)


def main() -> None:
    from isaacsim import SimulationApp

    simulation_app = SimulationApp({"headless": False})

    try:
        from isaacsim.core.api import World
        from isaacsim.core.api.objects import DynamicCuboid, FixedCuboid, VisualCuboid
    except ImportError:
        from omni.isaac.core import World
        from omni.isaac.core.objects import DynamicCuboid, FixedCuboid, VisualCuboid
    from pxr import UsdGeom

    world = World(stage_units_in_meters=1.0)
    world.scene.add_default_ground_plane()

    world.scene.add(
        FixedCuboid(
            prim_path="/World/Table",
            name="table",
            position=TABLE_POSITION,
            scale=(0.8, 0.6, 0.8),
            color=_color(0.45, 0.28, 0.12),
        )
    )
    red_cup = world.scene.add(
        DynamicCuboid(
            prim_path="/World/RedCup",
            name="red_cup",
            position=CUP_INITIAL_POSITION,
            scale=(0.12, 0.12, 0.2),
            color=_color(1.0, 0.0, 0.0),
        )
    )

    world.scene.add(
        FixedCuboid(
            prim_path="/World/Shelf",
            name="shelf",
            position=SHELF_POSITION,
            scale=(0.6, 0.35, 1.2),
            color=_color(0.2, 0.2, 0.2),
        )
    )
    world.scene.add(
        VisualCuboid(
            prim_path="/World/ShelfPlaceMarker",
            name="shelf_place_marker",
            position=SHELF_PLACE_POSITION,
            scale=(0.18, 0.18, 0.04),
            color=_color(0.0, 0.9, 0.2),
        )
    )
    world.scene.add(
        VisualCuboid(
            prim_path="/World/TableGraspMarker",
            name="table_grasp_marker",
            position=(1.6, 0.0, 1.05),
            scale=(0.16, 0.16, 0.04),
            color=_color(0.9, 0.9, 0.0),
        )
    )

    robot_parts = {
        "base": world.scene.add(
            VisualCuboid(
                prim_path="/World/RobotBase",
                name="robot_base",
                position=(0.0, 0.0, 0.12),
                scale=(0.45, 0.32, 0.24),
                color=_color(0.1, 0.35, 0.9),
            )
        ),
        "mast": world.scene.add(
            VisualCuboid(
                prim_path="/World/RobotMast",
                name="robot_mast",
                position=(0.12, 0.0, 0.44),
                scale=(0.08, 0.08, 0.64),
                color=_color(0.08, 0.08, 0.08),
            )
        ),
        "arm": world.scene.add(
            VisualCuboid(
                prim_path="/World/RobotArm",
                name="robot_arm",
                position=(0.38, 0.0, 0.68),
                scale=(0.44, 0.06, 0.06),
                color=_color(0.0, 0.55, 0.9),
            )
        ),
        "gripper_left": world.scene.add(
            VisualCuboid(
                prim_path="/World/RobotGripperLeft",
                name="robot_gripper_left",
                position=(0.62, 0.07, 0.68),
                scale=(0.08, 0.04, 0.14),
                color=_color(0.02, 0.02, 0.02),
            )
        ),
        "gripper_right": world.scene.add(
            VisualCuboid(
                prim_path="/World/RobotGripperRight",
                name="robot_gripper_right",
                position=(0.62, -0.07, 0.68),
                scale=(0.08, 0.04, 0.14),
                color=_color(0.02, 0.02, 0.02),
            )
        ),
    }

    UsdGeom.SetStageUpAxis(world.stage, UsdGeom.Tokens.z)
    world.reset()

    output_path = Path(__file__).resolve().parents[1] / "scenes" / "cup_to_shelf.usd"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    world.stage.GetRootLayer().Export(str(output_path))
    print(f"Saved scene to {output_path}")

    scene_bridge = SceneSocketBridge(robot_parts, red_cup)
    try:
        while simulation_app.is_running():
            scene_bridge.update()
            world.step(render=True)
    finally:
        scene_bridge.shutdown()
        simulation_app.close()


def _color(red: float, green: float, blue: float) -> IsaacColor:
    return IsaacColor((red, green, blue))


def _body_to_world(
    x: float,
    y: float,
    yaw: float,
    offset: tuple[float, float, float],
) -> tuple[float, float, float]:
    offset_x, offset_y, offset_z = offset
    cos_yaw = math.cos(yaw)
    sin_yaw = math.sin(yaw)
    return (
        x + cos_yaw * offset_x - sin_yaw * offset_y,
        y + sin_yaw * offset_x + cos_yaw * offset_y,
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


if __name__ == "__main__":
    main()
