"""Executable validation tests for the scoped eventuality registry."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_committed_eventuality_registry_is_valid():
    result = subprocess.run(
        [sys.executable, "scripts/validate_eventuality_registry.py"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "Validated 20 eventualities." in result.stdout


def test_registry_event_ids_are_unique_and_statuses_are_explicit():
    registry = json.loads(
        (ROOT / "docs/assurance/EVENTUALITY_REGISTRY.json").read_text(encoding="utf-8")
    )
    ids = [event["id"] for event in registry["events"]]
    assert len(ids) == len(set(ids))
    assert all(event["status"] in {
        "NOT_IMPLEMENTED", "NOT_TESTED", "PASS", "FAIL", "BLOCKED", "NOT_APPLICABLE"
    } for event in registry["events"])
