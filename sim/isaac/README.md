# Isaac Sim

该目录包含 Isaac Sim 最小场景脚本、语义目标配置和运行说明。

## 最小 demo 场景

- 一个简化移动操作机器人：差速底盘 + 单机械臂 + gripper。
- 一个桌子，桌上放置 red cup。
- 一个 shelf 作为放置目标。
- 一个内置 socket server：接收外部 ROS2 scene bridge 推送的机器人和 red cup 位姿。

当前第一版验证最小可演示闭环：`navigate_to(table)` 和 `navigate_to(shelf)` 通过外部 ROS2 scene bridge 驱动简化底盘，`pick(red cup)` 和 `place(shelf)` 通过固定抓取/放置命令移动杯子。`look_for` 继续由 ROS2 mock server 返回成功。

## 场景生成

使用 Isaac Sim 自带的 Python 环境运行：

```bash
./python.sh /home/qj00423/github/robot_agent/sim/isaac/scripts/create_cup_to_shelf_scene.py
```

脚本会创建：

- `/World/Table`
- `/World/RedCup`
- `/World/Shelf`
- `/World/RobotBase`
- `/World/RobotMast`
- `/World/RobotArm`
- `/World/RobotGripperLeft`
- `/World/RobotGripperRight`
- `/World/TableGraspMarker`
- `/World/ShelfPlaceMarker`

并导出到 `sim/isaac/scenes/cup_to_shelf.usd`。

脚本不会 import `rclpy`。它只监听本地 socket：

```text
127.0.0.1:8765
```

外部 ROS2 Humble 节点 `isaac_scene_socket_bridge` 会连接该 socket，并持续推送机器人和杯子位姿。

语义导航目标配置在：

```text
sim/isaac/config/semantic_targets.yaml
```

其中 `table` 和 `shelf` 必须与 planner 输出的 target 字符串保持一致。抓取和放置命令配置在：

```text
sim/isaac/config/manipulation_targets.yaml
```

## 实施建议

1. 优先使用 Isaac Sim 或社区已有移动操作机器人资产，避免第一版自造完整 USD。
2. 先让 `navigate_to(table)` 和 `navigate_to(shelf)` 在仿真中稳定工作。
3. `pick(red cup)` 第一版可以使用固定 grasp pose，后续再替换为检测/位姿估计。
4. 保持仿真层只实现技能能力，不把高层任务规划逻辑写进 Isaac 脚本。

## ROS2 场景桥验证

ROS2 mock 闭环跑通后，再启动 Isaac Sim 场景脚本。另开终端启动 hybrid launch，它会启动外部 ROS2 scene bridge。先确认基础话题存在：

```bash
source /opt/ros/humble/setup.bash
source /home/qj00423/github/robot_agent/ros2_ws/install/setup.bash
ros2 topic list
ros2 topic echo /odom --once
```

hybrid 模式由外部 ROS2 scene bridge 提供：

- `/odom`：机器人当前位姿。
- `/cmd_vel` 订阅：底盘速度控制输入。
- `/robot_agent/manipulation_command` 订阅：`pick/place` 可视化命令输入。
- `127.0.0.1:8765` socket 输出：同步位姿到 Isaac 画面。

如果你的 Isaac 场景使用了不同话题名，可以通过 launch 参数传入：

```bash
ros2 launch robot_agent_bringup isaac_hybrid.launch.py \
  odom_topic:=/your_odom \
  cmd_vel_topic:=/your_cmd_vel \
  manipulation_command_topic:=/your_command_topic \
  socket_host:=127.0.0.1 \
  socket_port:=8765
```

## 端到端验证

启动 Isaac 场景脚本后，另开终端启动 hybrid skill servers：

```bash
source /opt/ros/humble/setup.bash
cd /home/qj00423/github/robot_agent/ros2_ws
colcon build --symlink-install
source install/setup.bash
ros2 launch robot_agent_bringup isaac_hybrid.launch.py
```

可以先单独发送 action goal：

```bash
ros2 action send_goal /navigate_to robot_agent_msgs/action/NavigateTo "{target: table}"
ros2 action send_goal /pick robot_agent_msgs/action/Pick "{object: 'red cup'}"
ros2 action send_goal /navigate_to robot_agent_msgs/action/NavigateTo "{target: shelf}"
ros2 action send_goal /place robot_agent_msgs/action/Place "{target: shelf}"
```

最后运行完整 agent：

```bash
source /opt/ros/humble/setup.bash
source /home/qj00423/github/robot_agent/ros2_ws/install/setup.bash
python3 -m robot_agent.cli --backend ros2 "把桌上的红杯子放到架子上"
```

该 demo 的抓放是可视化级别：杯子会在 `pick` 后附着到 gripper 附近，在 `place` 后移动到 shelf 放置 marker。后续接真实机械臂、gripper、MoveIt 2 或 Isaac ROS bridge 时，可以替换 `robot_agent_skills` 中的简化 manipulation server。
