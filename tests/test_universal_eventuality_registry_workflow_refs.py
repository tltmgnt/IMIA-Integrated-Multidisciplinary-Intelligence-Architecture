import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json"


def test_e073_workflow_references_are_concrete_affected_workflows():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    event = next(row for row in registry["events"] if row["event_id"] == "E073")

    assert event["mapping_status"] == "PARTIALLY_MAPPED"
    for reference in event["test_refs"]:
        assert reference.startswith("workflow:")
        workflow_path = reference.removeprefix("workflow:")
        assert workflow_path in event["affected_components"]
        assert workflow_path.startswith(".github/workflows/")
        assert (ROOT / workflow_path).is_file()


def test_universal_eventuality_registry_validator_accepts_typed_workflow_refs():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/validate_universal_eventuality_registry.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "PASS: Draft 2020-12 schemas and canonical catalog linkage" in result.stdout

def test_e074_remains_unmapped_until_event_classifier_is_implemented():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    event = next(row for row in registry["events"] if row["event_id"] == "E074")

    assert event["mapping_status"] == "UNMAPPED"
    assert event["source_component"] is None
    assert event["test_refs"] == []
    assert event["evidence_artifact_refs"] == []
    assert all(value != "PASS" for value in event["coverage"].values())
    assert "do not establish UEM event classification or handling" in event["mapping_notes"]

def test_unverified_research_and_environment_events_are_not_mapped_as_classifiers():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    events = {row["event_id"]: row for row in registry["events"]}

    for event_id in ("E074", "E077", "E104", "E143"):
        event = events[event_id]
        assert event["mapping_status"] == "UNMAPPED"
        assert event["source_component"] is None
        assert event["test_refs"] == []
        assert event["evidence_artifact_refs"] == []
        assert all(value != "PASS" for value in event["coverage"].values())
