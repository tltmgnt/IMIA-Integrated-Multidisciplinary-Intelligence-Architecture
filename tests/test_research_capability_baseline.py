import copy
import hashlib

import pytest

from imia.research_capability_baseline import (
    SCHEMA,
    STAGES,
    evaluate_research_capability_baseline,
    verify_baseline_report_fingerprint,
)

COMMIT = "a" * 40


def evidence(evidence_id="evidence-1", kind="SOFTWARE_TEST"):
    return {
        "evidence_id": evidence_id, "kind": kind,
        "artifact_sha256": hashlib.sha256(evidence_id.encode()).hexdigest(),
        "source_commit": COMMIT,
    }


def baseline():
    return {
        "schema": SCHEMA, "baseline_id": "baseline-001",
        "objective": "Measure mathematical research workflow coverage",
        "started_at": "2026-12-24T12:00:00Z", "source_commit": COMMIT,
        "stages": [
            {"stage_id": stage, "status": "NOT_RUN", "evidence": []}
            for stage in STAGES
        ],
    }


def test_empty_baseline_is_incomplete_not_successful():
    result = evaluate_research_capability_baseline(baseline())
    assert result["status"] == "BASELINE_INCOMPLETE"
    assert result["stage_counts"]["NOT_RUN"] == len(STAGES)
    assert result["execution_completion_ratio"] == 0
    assert result["scientific_acceptance"] == "NOT_ESTABLISHED"
    assert verify_baseline_report_fingerprint(result)


def test_passed_stage_requires_commit_bound_evidence():
    record = baseline()
    record["stages"][0] = {
        "stage_id": STAGES[0], "status": "PASSED", "evidence": [evidence()],
    }
    result = evaluate_research_capability_baseline(record)
    assert result["stage_counts"]["PASSED"] == 1
    assert result["status"] == "BASELINE_INCOMPLETE"


def test_passed_stage_without_evidence_invalidates_baseline():
    record = baseline()
    record["stages"][0] = {
        "stage_id": STAGES[0], "status": "PASSED", "evidence": [],
    }
    result = evaluate_research_capability_baseline(record)
    assert result["status"] == "BASELINE_INVALID"
    assert f"PASSED_STAGE_WITHOUT_EVIDENCE:{STAGES[0]}" in result["validation_errors"]


def test_duplicate_stage_and_evidence_ids_are_rejected():
    record = baseline()
    record["stages"][0] = {
        "stage_id": STAGES[0], "status": "PASSED",
        "evidence": [evidence("same"), evidence("same")],
    }
    record["stages"][1] = {
        "stage_id": STAGES[0], "status": "NOT_RUN", "evidence": [],
    }
    result = evaluate_research_capability_baseline(record)
    assert result["status"] == "BASELINE_INVALID"
    assert f"DUPLICATE_STAGE:{STAGES[0]}" in result["validation_errors"]
    assert "DUPLICATE_EVIDENCE_ID:same" in result["validation_errors"]


def test_stale_commit_and_malformed_digest_are_rejected():
    record = baseline()
    bad = evidence()
    bad["source_commit"] = "b" * 40
    bad["artifact_sha256"] = "not-a-digest"
    record["stages"][0] = {
        "stage_id": STAGES[0], "status": "PASSED", "evidence": [bad],
    }
    result = evaluate_research_capability_baseline(record)
    assert result["status"] == "BASELINE_INVALID"
    assert f"EVIDENCE_COMMIT_MISMATCH:{STAGES[0]}:0" in result["validation_errors"]
    assert f"EVIDENCE_DIGEST_INVALID:{STAGES[0]}:0" in result["validation_errors"]


def test_failed_and_blocked_stages_need_reasons():
    record = baseline()
    record["stages"][0] = {
        "stage_id": STAGES[0], "status": "FAILED", "evidence": [],
    }
    result = evaluate_research_capability_baseline(record)
    assert f"STAGE_REASON_REQUIRED:{STAGES[0]}" in result["validation_errors"]


def test_unknown_evidence_kind_is_rejected():
    record = baseline()
    record["stages"][0] = {
        "stage_id": STAGES[0], "status": "PASSED",
        "evidence": [evidence(kind="MODEL_SAYS_TRUE")],
    }
    result = evaluate_research_capability_baseline(record)
    assert result["status"] == "BASELINE_INVALID"
    assert f"EVIDENCE_KIND_INVALID:{STAGES[0]}:0" in result["validation_errors"]


def test_all_stages_pass_means_workflow_complete_not_scientific_acceptance():
    record = baseline()
    record["stages"] = [
        {
            "stage_id": stage, "status": "PASSED",
            "evidence": [evidence(f"evidence-{index}")],
        }
        for index, stage in enumerate(STAGES)
    ]
    result = evaluate_research_capability_baseline(record)
    assert result["status"] == "BASELINE_WORKFLOW_COMPLETE"
    assert result["execution_completion_ratio"] == 1
    assert result["scientific_acceptance"] == "NOT_ESTABLISHED"
    assert result["interpretation"]["computational_reproduction_is_not_empirical_replication"]


def test_report_fingerprint_detects_mutation():
    result = evaluate_research_capability_baseline(baseline())
    assert verify_baseline_report_fingerprint(result)
    changed = copy.deepcopy(result)
    changed["status"] = "BASELINE_WORKFLOW_COMPLETE"
    assert not verify_baseline_report_fingerprint(changed)


def test_malformed_enum_values_are_reported_without_crashing():
    record = baseline()
    record["stages"][0] = {
        "stage_id": STAGES[0], "status": [], "evidence": [
            {"evidence_id": "bad-kind", "kind": [], "artifact_sha256": "0" * 64,
             "source_commit": COMMIT}
        ],
    }
    result = evaluate_research_capability_baseline(record)
    assert result["status"] == "BASELINE_INVALID"
    assert f"INVALID_STAGE_STATUS:{STAGES[0]}" in result["validation_errors"]
    assert f"EVIDENCE_KIND_INVALID:{STAGES[0]}:0" in result["validation_errors"]


def test_non_mapping_input_is_rejected():
    with pytest.raises(TypeError):
        evaluate_research_capability_baseline([])
