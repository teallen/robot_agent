"""Semantic target loading for simple Isaac navigation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SemanticTarget:
    """A named 2D navigation target."""

    name: str
    x: float
    y: float
    yaw: float


def load_semantic_targets(path: str | Path) -> dict[str, SemanticTarget]:
    """Load a small YAML subset: target -> x/y/yaw floats.

    The parser intentionally supports only the flat structure used by this
    demo, keeping the ROS2 package free of an extra PyYAML dependency.
    """

    target_path = Path(path)
    if not target_path.exists():
        raise FileNotFoundError(f"Semantic target file not found: {target_path}")

    raw_targets: dict[str, dict[str, float]] = {}
    current_name: str | None = None
    for line_number, raw_line in enumerate(target_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue

        if not line.startswith(" "):
            if not line.endswith(":"):
                raise ValueError(f"Invalid target header at line {line_number}: {raw_line}")
            current_name = line[:-1].strip()
            if not current_name:
                raise ValueError(f"Empty target name at line {line_number}")
            raw_targets[current_name] = {}
            continue

        if current_name is None:
            raise ValueError(f"Field without target at line {line_number}: {raw_line}")
        key, separator, value = line.strip().partition(":")
        if separator != ":":
            raise ValueError(f"Invalid field at line {line_number}: {raw_line}")
        raw_targets[current_name][key.strip()] = float(value.strip())

    targets: dict[str, SemanticTarget] = {}
    for name, fields in raw_targets.items():
        missing = {"x", "y", "yaw"} - fields.keys()
        if missing:
            raise ValueError(f"Target '{name}' is missing field(s): {', '.join(sorted(missing))}")
        targets[name] = SemanticTarget(name=name, x=fields["x"], y=fields["y"], yaw=fields["yaw"])
    return targets
