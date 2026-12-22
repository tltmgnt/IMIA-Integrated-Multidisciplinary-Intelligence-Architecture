import hashlib
import json
from datetime import datetime, timezone

import pytest

from imia.discrepancy_analysis import analyze_discrepancy
from imia.reproduction_engine import ReproductionEngine, ReproductionError


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def manifest(output):
    return {
        "experiment_id": "exp-16", "claim_id": "claim-16",
        "code_digest": "sha256:" + "1" * 64,
        "dataset_digest": "sha256:" + "2" * 64,
        "environment_digest": "sha256:" + "3" * 64,
        "expected_output_digest": digest(output),
    }


def make_run(m, output, status="FAILED", **changes):
    run = {
        "run_id": "run-16", "experiment_id": m["experiment_id"],
        "claim_id": m["claim_id"], "manifest_digest": ReproductionEngine.validate_manifest(m),
        "code_digest": m["code_digest"], "dataset_digest": m["dataset_digest"],
        "environment_digest": m["environment_digest"], "output_digest": digest(output),
        "status": status,
    }
    run.update(changes)
    return run


def test_classifies_output_discrepancy_and_revalidation_signal():
    expected = {"result": 7}
    m = manifest(expected)
    dossier = analyze_discrepancy(m, make_run(m, {"result": 8}),
        prior_claim_state={"disposition": "SUPPORTED"},
        analyzed_at=datetime(2026, 12, 22, tzinfo=timezone.utc))
    assert dossier["disposition"] == "DISCREPANCY_REQUIRES_DIAGNOSIS"
    assert dossier["mismatches"][0]["dimension"] == "output"
    assert dossier["revalidation"]["recommended"] is True
    assert dossier["revalidation"]["automatic_claim_invalidation"] is False


def test_classifies_code_data_and_environment_separately():
    expected = {"result": 7}
    m = manifest(expected)
    run = make_run(m, expected, status="FAILED",
        code_digest="sha256:" + "a" * 64,
        dataset_digest="sha256:" + "b" * 64,
        environment_digest="sha256:" + "c" * 64)
    dossier = analyze_discrepancy(m, run)
    assert {x["dimension"] for x in dossier["mismatches"]} == {
        "code", "data", "environment"
    }


def test_methodology_and_measurement_are_reviewable_dimensions():
    expected = {"result": 7}
    m = manifest(expected)
    dossier = analyze_discrepancy(m, make_run(m, {"result": 7}, status="FAILED"),
        diagnostic_observations={
            "methodology": {"description": "Protocol deviation recorded", "evidence_refs": ["lab:42"]},
            "measurement": {"description": "Calibration record unavailable", "evidence_refs": ["cal:9"]},
        })
    assert {x["dimension"] for x in dossier["mismatches"]} == {"methodology", "measurement"}


def test_inconclusive_run_triggers_revalidation_even_without_mismatch():
    expected = {"result": 7}
    m = manifest(expected)
    dossier = analyze_discrepancy(m, make_run(m, expected, status="INCONCLUSIVE"))
    assert dossier["disposition"] == "INSUFFICIENT_EXECUTION_EVIDENCE"
    assert dossier["revalidation"]["recommended"] is True


def test_matching_reproduction_has_no_discrepancy():
    expected = {"result": 7}
    m = manifest(expected)
    dossier = analyze_discrepancy(m, make_run(m, expected, status="REPRODUCED"))
    assert dossier["disposition"] == "NO_RECORDED_DISCREPANCY"
    assert dossier["revalidation"]["recommended"] is False


def test_rejects_claim_or_manifest_binding_mismatch():
    expected = {"result": 7}
    m = manifest(expected)
    run = make_run(m, expected, claim_id="other-claim")
    with pytest.raises(ReproductionError):
        analyze_discrepancy(m, run)


def test_rejects_unknown_diagnostic_dimension():
    expected = {"result": 7}
    m = manifest(expected)
    with pytest.raises(ReproductionError):
        analyze_discrepancy(m, make_run(m, expected), diagnostic_observations={"weather": {}})


def test_hypotheses_are_unranked_not_causal_claims():
    expected = {"result": 7}
    m = manifest(expected)
    dossier = analyze_discrepancy(m, make_run(m, {"result": 8}))
    assert dossier["competing_hypotheses"][0]["confidence"] == "UNRANKED"
    assert "not an executed experiment" in dossier["epistemic_limits"][2]
