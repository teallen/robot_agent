from robot_agent.executor import SkillExecutor
from robot_agent.planner import RuleBasedPlanner
from robot_agent.schemas import SkillName
from robot_agent.skills import MockSkillBackend


def test_executor_runs_all_mock_skills_for_successful_plan():
    plan = RuleBasedPlanner().plan("把桌上的红杯子放到架子上")
    backend = MockSkillBackend()

    report = SkillExecutor(backend).execute(plan)

    assert report.ok is True
    assert len(report.steps) == 5
    assert [call.skill for call in backend.calls] == [step.action.skill for step in report.steps]


def test_executor_stops_on_first_failure():
    plan = RuleBasedPlanner().plan("把桌上的红杯子放到架子上")
    backend = MockSkillBackend(fail_on={SkillName.PICK})

    report = SkillExecutor(backend).execute(plan)

    assert report.ok is False
    assert len(report.steps) == 3
    assert report.steps[-1].action.skill == SkillName.PICK
