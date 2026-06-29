"""Command-line entry point for the local robot-agent demo."""

from __future__ import annotations

import argparse
import json

from robot_agent.executor import SkillExecutor
from robot_agent.planner import RuleBasedPlanner
from robot_agent.skills import MockSkillBackend, SkillBackend

DEFAULT_INSTRUCTION = "把桌上的红杯子放到架子上"


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the mock robot-agent demo.")
    parser.add_argument(
        "--backend",
        choices=("mock", "ros2"),
        default="mock",
        help="Skill backend to use.",
    )
    parser.add_argument(
        "instruction",
        nargs="?",
        default=DEFAULT_INSTRUCTION,
        help="Natural-language robot task.",
    )
    args = parser.parse_args()

    planner = RuleBasedPlanner()
    plan = planner.plan(args.instruction)
    backend = _create_backend(args.backend)
    try:
        report = SkillExecutor(backend).execute(plan)
    finally:
        close = getattr(backend, "close", None)
        if close is not None:
            close()

    print(
        json.dumps(
            {
                "instruction": args.instruction,
                "plan": plan.to_list(),
                "execution": report.to_dict(),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def _create_backend(backend_name: str) -> SkillBackend:
    if backend_name == "mock":
        return MockSkillBackend()
    if backend_name == "ros2":
        from robot_agent.skills import Ros2SkillBackend

        return Ros2SkillBackend()
    raise ValueError(f"Unsupported backend '{backend_name}'")


if __name__ == "__main__":
    main()
