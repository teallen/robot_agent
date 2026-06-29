# robot_agent_skills

这里实现 ROS2 skill servers。当前提供 `mock_skills` 节点，启动后会注册四个 Action server：

- `/navigate_to`
- `/look_for`
- `/pick`
- `/place`

当前行为对齐 Python 的 `MockSkillBackend`：默认全部成功，`look_for` 返回 `visible=true`。

此外还提供 hybrid 模式入口：

- `isaac_navigate_to`：真实 `/navigate_to` server，读取语义目标配置，订阅 `/odom`，发布 `/cmd_vel`。
- `mock_non_navigation_skills`：只注册 `/look_for`、`/pick`、`/place`，用于避免和真实 `/navigate_to` 冲突。

后续可逐个把 mock server 替换为真实控制能力：

- `navigate_to` -> Nav2 `NavigateToPose` 或语义位置解析后调用 Nav2。
- `look_for` -> 相机图像、检测模型或 VLM 可见性判断。
- `pick` -> MoveIt 2 轨迹规划、夹爪控制和抓取状态检查。
- `place` -> MoveIt 2 放置轨迹、夹爪释放和结果检查。

启动命令：

```bash
ros2 run robot_agent_skills mock_skills
```

hybrid 模式通常通过 bringup 启动：

```bash
ros2 launch robot_agent_bringup isaac_hybrid.launch.py
```
