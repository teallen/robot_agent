# robot_agent_msgs

这里定义 ROS2 Action 接口。第一批接口与 Python schema 对齐：

- `NavigateTo.action`: `target` name，返回 `success` 和 `message`。
- `LookFor.action`: `object` name，返回 `success`、`visible` 和 `message`。
- `Pick.action`: `object` name，返回 `success` 和 `message`。
- `Place.action`: `target` name，返回 `success` 和 `message`。

这些 Action 是 transport 层契约，高层 planner 仍只输出 `robot_agent.schemas.ActionPlan`。
