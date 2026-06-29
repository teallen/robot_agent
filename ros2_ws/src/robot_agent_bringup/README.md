# robot_agent_bringup

这里放 ROS2 launch、参数和仿真启动入口。当前可用入口：

```bash
ros2 launch robot_agent_bringup mock_skills.launch.py
```

该 launch 会启动 `robot_agent_skills` 中的 mock Action servers。

Isaac hybrid 入口：

```bash
ros2 launch robot_agent_bringup isaac_hybrid.launch.py
```

该 launch 会启动真实 `/navigate_to` server 和非导航 mock servers。可选参数：

- `targets_file`：语义目标配置路径。
- `odom_topic`：Isaac 里机器人里程计话题，默认 `/odom`。
- `cmd_vel_topic`：Isaac 里底盘速度控制话题，默认 `/cmd_vel`。

建议 launch 组合：

- Isaac Sim ROS2 bridge。
- robot description 和 joint state publisher。
- Nav2 bringup。
- MoveIt 2 move_group。
- robot-agent executor 节点或外部 Python CLI。

第一阶段先启动 mock 节点，等 Isaac 场景和机器人模型稳定后再逐步替换为真实控制。
