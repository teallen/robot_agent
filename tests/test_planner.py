from robot_agent.planner import RuleBasedPlanner, VLMPlanner


def test_rule_based_planner_creates_cup_transfer_plan():
    plan = RuleBasedPlanner().plan("把桌上的红杯子放到架子上")

    assert plan.to_list() == [
        {"skill": "navigate_to", "target": "table"},
        {"skill": "look_for", "object": "red cup"},
        {"skill": "pick", "object": "red cup"},
        {"skill": "navigate_to", "target": "shelf"},
        {"skill": "place", "target": "shelf"},
    ]


def test_vlm_planner_validates_client_output():
    class FakeClient:
        def generate_plan(self, instruction: str) -> list[dict]:
            assert instruction == "move the red cup to the shelf"
            return [
                {"skill": "navigate_to", "target": "table"},
                {"skill": "look_for", "object": "red cup"},
                {"skill": "pick", "object": "red cup"},
                {"skill": "navigate_to", "target": "shelf"},
                {"skill": "place", "target": "shelf"},
            ]

    plan = VLMPlanner(FakeClient()).plan("move the red cup to the shelf")

    assert len(plan) == 5
