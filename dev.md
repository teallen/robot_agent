具身智能领域，用VLM做一个robot agent，生成机器人的动作序列。类似一个robot agent。有没有什么比较好的什么方案，需求是轮式双臂机器人，基本能力有基于slam的底盘移动，抓取等操作。我想基于仿真搞一个最小demo出来，有什么方案？

方案设计
用“VLM/LLM 做高层规划 + ROS2 技能库执行”
仿真底座：Isaac Sim + ROS2 Humble


最小 demo 架构

用户指令
  ↓
VLM/LLM Planner
  ↓ 生成结构化动作序列
[
  {"skill": "navigate_to", "target": "table"},
  {"skill": "detect_object", "object": "red cup"},
  {"skill": "pick", "object": "red cup"},
  {"skill": "navigate_to", "target": "shelf"},
  {"skill": "place", "target": "shelf"}
]
  ↓
Skill Executor
  ├─ Nav2 / Isaac navigation：底盘移动
  ├─ MoveIt 2：双臂/单臂轨迹规划
  ├─ Grasp pose：简单规则/ FoundationPose / GroundingDINO + SAM
  └─ BT/状态机：失败重试、超时、检查


最小 demo 用 “VLM planner + ROS2 skill API + Isaac Sim”


可以做的最小 demo

场景：机器人把桌上的杯子拿到架子上。

第一阶段只做：

navigate_to(table)：Nav2 或 Isaac 内部导航
look_for(object)：VLM 判断目标是否可见
pick(object)：先用固定 grasp pose 或简单抓取点
navigate_to(shelf)
place(target)


技术栈建议

最稳路线：
Isaac Sim
ROS2
Nav2
MoveIt 2
BehaviorTree.CPP
VLM planner
Python skill server


优先别自己造轮式双臂 USD。先用：

方案：简化移动操作机器人

差速底盘
一个机械臂 + gripper