#!/usr/bin/env python3
"""Ensure the central workflow_run intake enumerates every repository workflow."""
from __future__ import annotations

import re
import sys
from pathlib import Path


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def repository_workflow_names(directory: Path) -> set[str]:
    names: set[str] = set()
    for path in sorted((*directory.glob("*.yml"), *directory.glob("*.yaml"))):
        text = path.read_text(encoding="utf-8")
        match = re.search(r"^name:\s*(.*?)\s*$", text, re.MULTILINE)
        if not match:
            raise ValueError(f"{path}: missing top-level workflow name")
        name = unquote(match.group(1))
        if not name:
            raise ValueError(f"{path}: workflow name must not be empty")
        if name in names:
            raise ValueError(f"duplicate workflow name: {name}")
        names.add(name)
    return names


def configured_workflow_run_names(workflow_path: Path) -> set[str]:
    lines = workflow_path.read_text(encoding="utf-8").splitlines()
    event_index = next(
        (i for i, line in enumerate(lines) if line == "  workflow_run:"),
        None,
    )
    if event_index is None:
        raise ValueError(f"{workflow_path}: missing workflow_run trigger")

    block: list[str] = []
    for line in lines[event_index + 1:]:
        if line and not line.startswith(" "):
            break
        block.append(line)

    names: set[str] = set()
    in_names = False
    for line in block:
        if re.fullmatch(r"    workflows:\s*", line):
            in_names = True
            continue
        if in_names:
            match = re.fullmatch(r'      - ["\'](.+)["\']', line)
            if match:
                name = match.group(1)
                if name in names:
                    raise ValueError(f"duplicate workflow_run entry: {name}")
                names.add(name)
                continue
            if line.startswith("    ") and not line.startswith("      -"):
                in_names = False
    if not names:
        raise ValueError(f"{workflow_path}: workflow_run.workflows must be non-empty")
    return names


def validate(directory: Path) -> list[str]:
    workflow_path = directory / "curriculum-evidence.yml"
    actual = repository_workflow_names(directory)
    configured = configured_workflow_run_names(workflow_path)
    workflow_text = workflow_path.read_text(encoding="utf-8")
    match = re.search(r"^name:\s*(.*?)\s*$", workflow_text, re.MULTILINE)
    if not match:
        raise ValueError(f"{workflow_path}: missing top-level workflow name")
    self_name = unquote(match.group(1))
    expected = actual - {self_name}
    missing = sorted(expected - configured)
    stale = sorted(configured - expected)
    errors = []
    if missing:
        errors.append("workflow_run is missing: " + ", ".join(missing))
    if stale:
        errors.append("workflow_run contains unknown workflows: " + ", ".join(stale))
    return errors


def main() -> int:
    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".github/workflows")
    try:
        errors = validate(directory)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    workflow_path = directory / "curriculum-evidence.yml"
    match = re.search(r"^name:\s*(.*?)\s*$", workflow_path.read_text(encoding="utf-8"), re.MULTILINE)
    expected_count = len(repository_workflow_names(directory) - {unquote(match.group(1))})
    print(f"Validated workflow_run coverage for {expected_count} non-self workflows.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
