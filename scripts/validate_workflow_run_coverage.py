#!/usr/bin/env python3
"""Validate wildcard workflow_run intake and its recursion guard."""
from __future__ import annotations

import re
import sys
from pathlib import Path

MAX_WORKFLOW_FILTER_NAMES = 20
SELF_GUARD = (
    "if: github.event_name != 'workflow_run' || "
    "github.event.workflow_run.name != github.workflow"
)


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


def workflow_run_block(workflow_text: str, workflow_path: Path) -> list[str]:
    lines = workflow_text.splitlines()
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
    return block


def configured_workflow_run_names(workflow_path: Path) -> list[str]:
    block = workflow_run_block(
        workflow_path.read_text(encoding="utf-8"), workflow_path
    )
    names: list[str] = []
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
                names.append(name)
                continue
            if line.startswith("    ") and not line.startswith("      -"):
                in_names = False
    return names


def validate(directory: Path) -> list[str]:
    workflow_path = directory / "curriculum-evidence.yml"
    workflow_text = workflow_path.read_text(encoding="utf-8")
    block = workflow_run_block(workflow_text, workflow_path)
    configured = configured_workflow_run_names(workflow_path)
    actual = repository_workflow_names(directory)
    match = re.search(r"^name:\s*(.*?)\s*$", workflow_text, re.MULTILINE)
    if not match:
        raise ValueError(f"{workflow_path}: missing top-level workflow name")
    self_name = unquote(match.group(1))
    errors: list[str] = []

    if len(configured) > MAX_WORKFLOW_FILTER_NAMES:
        errors.append(
            f"workflow_run.workflows has {len(configured)} names; "
            f"GitHub permits at most {MAX_WORKFLOW_FILTER_NAMES}"
        )
    expected_filter = ["*", f"!{self_name}"]
    if self_name in configured or f"!{self_name}" not in configured:
        errors.append(
            f"workflow_run must exclude its own workflow at event-filter level: {self_name}"
        )
    if configured != expected_filter:
        errors.append(
            "workflow_run.workflows must be exactly ['*', "
            f"'!{self_name}'] in that order to cover all other workflows without self-intake"
        )

    jobs_match = re.search(r"(?ms)^jobs:\s*\n(.*)$", workflow_text)
    jobs_text = jobs_match.group(1) if jobs_match else ""
    if SELF_GUARD not in jobs_text:
        errors.append(
            "capture job requires a self-event guard against its own workflow_run completion event"
        )
    if "types: [completed]" not in "\n".join(block):
        errors.append("workflow_run must retain types: [completed]")

    if self_name not in actual:
        errors.append("curriculum-evidence.yml name is not present in workflow inventory")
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
    count = len(repository_workflow_names(directory))
    print(
        "Validated wildcard workflow_run coverage for "
        f"{count} repository workflows; self-event guard is present."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
