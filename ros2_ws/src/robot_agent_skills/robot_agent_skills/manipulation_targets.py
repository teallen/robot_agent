"""Manipulation target loading for the Isaac visual demo."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ManipulationEntry:
    """A configured pick/place command for an object or target."""

    name: str
    command: str
    fields: dict[str, str]


@dataclass(frozen=True)
class ManipulationTargets:
    """Configured manipulation commands and the ROS2 command topic."""

    command_topic: str
    objects: dict[str, ManipulationEntry]
    targets: dict[str, ManipulationEntry]


def load_manipulation_targets(path: str | Path) -> ManipulationTargets:
    """Load the small YAML subset used by the demo.

    Supported shape:

    command_topic: /topic
    objects:
      red cup:
        command: pick:red cup
    targets:
      shelf:
        command: place:shelf
    """

    target_path = Path(path)
    if not target_path.exists():
        raise FileNotFoundError(f"Manipulation target file not found: {target_path}")

    command_topic = "/robot_agent/manipulation_command"
    raw_entries: dict[str, dict[str, dict[str, str]]] = {"objects": {}, "targets": {}}
    current_section: str | None = None
    current_name: str | None = None

    for line_number, raw_line in enumerate(target_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue

        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()

        if indent == 0:
            key, separator, value = stripped.partition(":")
            if separator != ":":
                raise ValueError(f"Invalid root field at line {line_number}: {raw_line}")
            key = key.strip()
            value = value.strip()
            if value:
                if key == "command_topic":
                    command_topic = value
                else:
                    raise ValueError(f"Unknown root field '{key}' at line {line_number}")
                current_section = None
                current_name = None
                continue

            if key not in raw_entries:
                raise ValueError(f"Unknown section '{key}' at line {line_number}")
            current_section = key
            current_name = None
            continue

        if indent == 2:
            if current_section is None:
                raise ValueError(f"Entry without section at line {line_number}: {raw_line}")
            if not stripped.endswith(":"):
                raise ValueError(f"Invalid entry header at line {line_number}: {raw_line}")
            current_name = stripped[:-1].strip()
            if not current_name:
                raise ValueError(f"Empty entry name at line {line_number}")
            raw_entries[current_section][current_name] = {}
            continue

        if indent == 4:
            if current_section is None or current_name is None:
                raise ValueError(f"Field without entry at line {line_number}: {raw_line}")
            key, separator, value = stripped.partition(":")
            if separator != ":":
                raise ValueError(f"Invalid entry field at line {line_number}: {raw_line}")
            raw_entries[current_section][current_name][key.strip()] = value.strip()
            continue

        raise ValueError(f"Unsupported indentation at line {line_number}: {raw_line}")

    return ManipulationTargets(
        command_topic=command_topic,
        objects=_build_entries(raw_entries["objects"], "object"),
        targets=_build_entries(raw_entries["targets"], "target"),
    )


def find_entry(entries: dict[str, ManipulationEntry], name: str) -> ManipulationEntry | None:
    """Find entries case-insensitively and treating underscores as spaces."""

    normalized_name = _normalize_name(name)
    for entry_name, entry in entries.items():
        if _normalize_name(entry_name) == normalized_name:
            return entry
    return None


def _build_entries(raw_entries: dict[str, dict[str, str]], label: str) -> dict[str, ManipulationEntry]:
    entries: dict[str, ManipulationEntry] = {}
    for name, fields in raw_entries.items():
        command = fields.get("command")
        if not command:
            raise ValueError(f"Manipulation {label} '{name}' is missing field: command")
        entries[name] = ManipulationEntry(name=name, command=command, fields=fields)
    return entries


def _normalize_name(name: str) -> str:
    return " ".join(name.replace("_", " ").casefold().split())
