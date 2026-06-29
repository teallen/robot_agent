# Robot Agent

一个面向最小仿真 demo 的 robot-agent 脚手架。第一版聚焦在可测试闭环：

```mermaid
flowchart TD
    userCommand[用户指令] --> planner[VLM_LLM_Planner]
    planner --> actionPlan[结构化动作序列]
    actionPlan --> executor[Skill_Executor]
    executor --> mockSkills[Mock_Skills]
    executor --> rosBoundary[ROS2_Skill_API_预留]
```

目标场景来自 `dev.md`：轮式移动操作机器人把桌上的杯子拿到架子上。当前实现先使用规则 planner 和 mock skills 跑通链路，后续可把 planner 替换为 VLM/LLM client，把 skills 替换为 ROS2 Action/Service client。

## 快速开始

```bash
python3 -m robot_agent.cli "把桌上的红杯子放到架子上"
```

输出会包含 planner 生成的结构化动作序列，以及 executor 执行每个 mock skill 的结果。

也可以在构建并 source ROS2 workspace 后切换到 ROS2 mock 后端：

```bash
python3 -m robot_agent.cli --backend ros2 "把桌上的红杯子放到架子上"
```

安装开发依赖后可运行测试：

```bash
python3 -m pip install -e ".[dev]"
pytest
```

## 核心目录

- `robot_agent/schemas/`：动作序列模型与校验。
- `robot_agent/planner/`：自然语言任务到动作序列的规划器接口与规则实现。
- `robot_agent/executor/`：技能执行器，负责顺序调度、失败中断和结果记录。
- `robot_agent/skills/`：技能接口和 mock skill 实现。
- `examples/`：可回放的任务和动作序列示例。
- `ros2_ws/`：ROS2 workspace 占位，后续接 Nav2、MoveIt 2、Isaac ROS bridge。
- `sim/isaac/`：Isaac Sim 场景与运行说明占位。

## ROS2 Mock 闭环

先启动 ROS2 mock skill servers：

```bash
source /opt/ros/humble/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
ros2 launch robot_agent_bringup mock_skills.launch.py
```

另开终端运行 Python agent：

```bash
source /opt/ros/humble/setup.bash
source ros2_ws/install/setup.bash
python3 -m robot_agent.cli --backend ros2 "把桌上的红杯子放到架子上"
```

该模式仍使用同一套 planner、schema 和 executor，只是把 skill backend 从本地 mock 替换为 ROS2 Action client。

## Isaac Hybrid 闭环

Isaac hybrid 模式把 `navigate_to` 接到外部 ROS2 场景桥的简化底盘控制，并把 `pick`、`place` 接到简化可视化抓放命令。Isaac 进程只运行 socket server，不直接 import `rclpy`，避免 Isaac Sim 6 的 Python 3.12 与 ROS2 Humble 的 Python 3.10 冲突。`look_for` 第一版仍使用 ROS2 mock。

先用 Isaac Sim 的 Python 环境生成并打开最小场景：

```bash
./python.sh /home/qj00423/github/robot_agent/sim/isaac/scripts/create_cup_to_shelf_scene.py
```

场景脚本会导出 `sim/isaac/scenes/cup_to_shelf.usd`，并启动一个本地 socket server：

- 监听 `127.0.0.1:8765`。
- 接收外部 ROS2 scene bridge 推送的机器人和杯子位姿。
- 在 Isaac 画面里更新简化机器人和 red cup。

再启动 hybrid skills 和外部 ROS2 scene bridge：

```bash
source /opt/ros/humble/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
ros2 launch robot_agent_bringup isaac_hybrid.launch.py
```

该 launch 会启动：

- `isaac_scene_socket_bridge`：订阅 `/cmd_vel`，发布 `/odom`，通过 socket 推送状态给 Isaac。
- `isaac_navigate_to`：根据 `/odom` 计算导航控制并发布 `/cmd_vel`。
- `mock_look_for_only`：mock 目标可见。
- `isaac_pick` / `isaac_place`：发布抓取/放置命令。

确认 ROS2 场景桥能看到 `/odom`：

```bash
source /opt/ros/humble/setup.bash
source ros2_ws/install/setup.bash
ros2 topic echo /odom --once
```

也可以单独验证动作服务：

```bash
ros2 action send_goal /navigate_to robot_agent_msgs/action/NavigateTo "{target: table}"
ros2 action send_goal /pick robot_agent_msgs/action/Pick "{object: 'red cup'}"
ros2 action send_goal /navigate_to robot_agent_msgs/action/NavigateTo "{target: shelf}"
ros2 action send_goal /place robot_agent_msgs/action/Place "{target: shelf}"
```

另开终端运行完整 agent：

```bash
source /opt/ros/humble/setup.bash
source ros2_ws/install/setup.bash
python3 -m robot_agent.cli --backend ros2 "把桌上的红杯子放到架子上"
```

预期效果：Isaac 画面中简化机器人移动到桌子附近，红杯子附着到 gripper 附近，再移动到架子附近并放到绿色放置 marker 上。

## 第一版动作协议

Planner 输出的是技能级动作，而不是关节角、速度或底层控制命令：

```json
[
  {"skill": "navigate_to", "target": "table"},
  {"skill": "look_for", "object": "red cup"},
  {"skill": "pick", "object": "red cup"},
  {"skill": "navigate_to", "target": "shelf"},
  {"skill": "place", "target": "shelf"}
]
```

这使得高层 VLM/LLM 规划和底层 ROS2 控制保持解耦。接入真实仿真时，优先替换 `robot_agent/skills/` 中的实现，保持 planner 输出协议稳定。

## 后续路线

1. 在 `ros2_ws/src/robot_agent_msgs/` 定义 Navigate、Pick、Place 等 Action/Service 接口。
2. 在 `ros2_ws/src/robot_agent_skills/` 实现 ROS2 skill client/server。
3. 在 Isaac Sim 中搭建 table、cup、shelf 场景，并通过 ROS2 bridge 接入机器人状态、相机和控制。
4. 把 `RuleBasedPlanner` 替换或包装为 VLM/LLM planner，要求输出通过 `robot_agent.schemas` 校验。
