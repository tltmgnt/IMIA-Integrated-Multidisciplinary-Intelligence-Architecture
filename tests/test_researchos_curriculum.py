"""Tests for the M1-M12 curriculum evidence inventory."""
from __future__ import annotations

import json

from imia.researchos_curriculum import CURRICULUM, audit_curriculum, main


def test_curriculum_registers_all_twelve_milestones():
    assert [item["id"] for item in CURRICULUM] == [
        f"M{number}" for number in range(1, 13)
    ]
    assert all(item["artifacts"] and item["acceptance"] for item in CURRICULUM)


def test_repository_inventory_is_explicitly_not_verified():
    report = audit_curriculum(".")
    assert report["milestone_count"] == 12
    assert report["overall_assurance_status"] == "NOT_VERIFIED"
    assert report["artifact_inventory_complete"] is True
    assert all(
        item["artifact_inventory"] == "PRESENT_VALIDATION_REQUIRED"
        for item in report["milestones"]
    )
    assert all(item["assurance_status"] == "NOT_VERIFIED" for item in report["milestones"])


def test_missing_artifact_is_reported_without_claiming_completion(tmp_path):
    report = audit_curriculum(tmp_path)
    assert report["artifact_inventory_complete"] is False
    assert report["missing_milestone_count"] == 12
    assert report["overall_assurance_status"] == "NOT_VERIFIED"
    assert all(
        item["artifact_inventory"] == "MISSING_ARTIFACTS"
        for item in report["milestones"]
    )


def test_cli_writes_machine_readable_report(tmp_path):
    output = tmp_path / "curriculum-report.json"
    result = main(["--repo-root", ".", "--output", str(output)])
    assert result == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["report_type"] == "RESEARCHOS_M1_M12_ARTIFACT_INVENTORY"
    assert report["milestone_count"] == 12
