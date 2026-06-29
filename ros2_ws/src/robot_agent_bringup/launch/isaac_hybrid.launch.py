"""Launch Isaac navigation, simplified manipulation, and mock look_for."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    bringup_share = Path(get_package_share_directory("robot_agent_bringup"))
    default_semantic_targets = str(bringup_share / "config" / "semantic_targets.yaml")
    default_manipulation_targets = str(bringup_share / "config" / "manipulation_targets.yaml")

    targets_file = LaunchConfiguration("targets_file")
    manipulation_targets_file = LaunchConfiguration("manipulation_targets_file")
    manipulation_command_topic = LaunchConfiguration("manipulation_command_topic")
    cmd_vel_topic = LaunchConfiguration("cmd_vel_topic")
    odom_topic = LaunchConfiguration("odom_topic")
    socket_host = LaunchConfiguration("socket_host")
    socket_port = LaunchConfiguration("socket_port")

    return LaunchDescription(
        [
            DeclareLaunchArgument("targets_file", default_value=default_semantic_targets),
            DeclareLaunchArgument("manipulation_targets_file", default_value=default_manipulation_targets),
            DeclareLaunchArgument(
                "manipulation_command_topic",
                default_value="/robot_agent/manipulation_command",
            ),
            DeclareLaunchArgument("cmd_vel_topic", default_value="/cmd_vel"),
            DeclareLaunchArgument("odom_topic", default_value="/odom"),
            DeclareLaunchArgument("socket_host", default_value="127.0.0.1"),
            DeclareLaunchArgument("socket_port", default_value="8765"),
            Node(
                package="robot_agent_skills",
                executable="isaac_scene_socket_bridge",
                name="robot_agent_isaac_scene_socket_bridge",
                output="screen",
                parameters=[
                    {
                        "socket_host": socket_host,
                        "socket_port": socket_port,
                        "cmd_vel_topic": cmd_vel_topic,
                        "odom_topic": odom_topic,
                        "manipulation_command_topic": manipulation_command_topic,
                        "manipulation_targets_file": manipulation_targets_file,
                    }
                ],
            ),
            Node(
                package="robot_agent_skills",
                executable="isaac_navigate_to",
                name="robot_agent_isaac_navigate_to",
                output="screen",
                parameters=[
                    {
                        "targets_file": targets_file,
                        "cmd_vel_topic": cmd_vel_topic,
                        "odom_topic": odom_topic,
                    }
                ],
            ),
            Node(
                package="robot_agent_skills",
                executable="mock_look_for_only",
                name="robot_agent_mock_look_for",
                output="screen",
            ),
            Node(
                package="robot_agent_skills",
                executable="isaac_pick",
                name="robot_agent_isaac_pick",
                output="screen",
                parameters=[
                    {
                        "targets_file": manipulation_targets_file,
                        "command_topic": manipulation_command_topic,
                    }
                ],
            ),
            Node(
                package="robot_agent_skills",
                executable="isaac_place",
                name="robot_agent_isaac_place",
                output="screen",
                parameters=[
                    {
                        "targets_file": manipulation_targets_file,
                        "command_topic": manipulation_command_topic,
                    }
                ],
            ),
        ]
    )
