# ROS2 Workspace

该目录包含 ROS2 Humble 侧的 mock 控制闭环。当前实现保持 Python planner、schema、executor 不变，只把 skill backend 从本地 mock 替换为 ROS2 Action client/server。

## 建议包划分

- `src/robot_agent_msgs/`：定义 NavigateTo、LookFor、Pick、Place Action 接口。
- `src/robot_agent_skills/`：实现 mock skill Action servers，后续可替换为 Nav2、MoveIt 2、感知服务。
- `src/robot_agent_bringup/`：集中放 mock 与后续仿真 launch 文件。

## 构建与运行

终端 1 启动 mock skill servers：

```bash
source /opt/ros/humble/setup.bash
cd /home/qj00423/github/robot_agent/ros2_ws
colcon build --symlink-install
source install/setup.bash
ros2 launch robot_agent_bringup mock_skills.launch.py
```

终端 2 运行完整 agent：

```bash
source /opt/ros/humble/setup.bash
source /home/qj00423/github/robot_agent/ros2_ws/install/setup.bash
cd /home/qj00423/github/robot_agent
python3 -m robot_agent.cli --backend ros2 "把桌上的红杯子放到架子上"
```

也可以先用 ROS2 CLI 探测单个 Action：

```bash
ros2 action list
ros2 action send_goal /navigate_to robot_agent_msgs/action/NavigateTo "{target: 'table'}" --feedback
```

## Isaac Hybrid 模式

Isaac hybrid 模式启动真实 `/navigate_to` Action server，并保留 `/look_for`、`/pick`、`/place` mock servers：

```bash
source /opt/ros/humble/setup.bash
cd /home/qj00423/github/robot_agent/ros2_ws
colcon build --symlink-install
source install/setup.bash
ros2 launch robot_agent_bringup isaac_hybrid.launch.py
```

如果 Isaac Sim 中的话题不是默认名称，可以通过 launch 参数指定：

```bash
ros2 launch robot_agent_bringup isaac_hybrid.launch.py \
  odom_topic:=/odom \
  cmd_vel_topic:=/cmd_vel
```

单独验证真实导航：

```bash
ros2 action send_goal /navigate_to robot_agent_msgs/action/NavigateTo "{target: 'table'}" --feedback
ros2 action send_goal /navigate_to robot_agent_msgs/action/NavigateTo "{target: 'shelf'}" --feedback
```

再运行完整 agent：

```bash
cd /home/qj00423/github/robot_agent
python3 -m robot_agent.cli --backend ros2 "把桌上的红杯子放到架子上"
```

## 接入顺序

1. 先把 `navigate_to` 从 mock server 替换为 Isaac Sim 中的简化底盘控制。
2. 再为 `pick`、`place` 接 MoveIt 2 或仿真中的简化抓取控制。
3. `look_for` 第一版可以返回相机视野中的 mock/规则结果，再替换成 VLM 或检测模型。
4. 保持 Python `SkillBackend.execute()` 契约不变，逐步替换 ROS2 server 实现。
