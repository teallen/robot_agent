from setuptools import setup

package_name = "robot_agent_skills"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="robot-agent contributors",
    maintainer_email="robot-agent@example.com",
    description="Mock ROS2 skill servers for the robot-agent demo.",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            "isaac_pick = robot_agent_skills.isaac_manipulation_servers:pick_main",
            "isaac_place = robot_agent_skills.isaac_manipulation_servers:place_main",
            "isaac_navigate_to = robot_agent_skills.isaac_navigate_to_server:main",
            "isaac_scene_socket_bridge = robot_agent_skills.isaac_scene_socket_bridge:main",
            "mock_look_for_only = robot_agent_skills.mock_servers:look_for_only_main",
            "mock_skills = robot_agent_skills.mock_servers:main",
            "mock_non_navigation_skills = robot_agent_skills.mock_servers:non_navigation_main",
        ],
    },
)
