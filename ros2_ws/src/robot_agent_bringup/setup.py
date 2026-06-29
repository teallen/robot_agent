from setuptools import setup

package_name = "robot_agent_bringup"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
        (
            f"share/{package_name}/config",
            ["config/semantic_targets.yaml", "config/manipulation_targets.yaml"],
        ),
        (
            f"share/{package_name}/launch",
            ["launch/isaac_hybrid.launch.py", "launch/mock_skills.launch.py"],
        ),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="robot-agent contributors",
    maintainer_email="robot-agent@example.com",
    description="Launch files for robot-agent demos.",
    license="Apache-2.0",
)
