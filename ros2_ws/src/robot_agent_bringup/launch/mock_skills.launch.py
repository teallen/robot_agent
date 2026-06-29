"""Launch mock ROS2 skill action servers."""

from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription(
        [
            Node(
                package="robot_agent_skills",
                executable="mock_skills",
                name="robot_agent_mock_skills",
                output="screen",
            )
        ]
    )
