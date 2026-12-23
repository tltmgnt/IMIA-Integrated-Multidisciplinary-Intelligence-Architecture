from dataclasses import replace
import pytest

from imia.tic_finding import (
    TIC_FINDING_SCHEMA, TICFinding, canonical_finding_digest, validate_tic_finding,
)


def make_finding(**changes):
    payload = {"gaps": [{"id": "missing-node:x", "kind": "missing_node"}]}
    values = dict(
        finding_id="finding-001",
        created_at="2026-12-23T12:00:00Z",
        observed_structure_ref="structure:observed-1",
        target_structure_ref="structure:target-1",
        dataset_ref="dataset:synthetic-1",
        dataset_sha256="a" * 64,
        observation_refs=("observation:1",),
        filtration={"metric": "euclidean", "construction": "vietoris-rips",
                    "max_dimension": 2, "max_edge_length": None},
        backend={"name": "imia-reference", "version": "0.1.0"},
        result={"payload": payload, "output_sha256": canonical_finding_digest(payload)},
        uncertainty={"status": "UNKNOWN", "details": None},
        evidence_refs=("evidence:source-1",),
        interpretation_status="COMPUTATIONALLY_SUPPORTED",
        provenance={"source": "synthetic test fixture"},
    )
    values.update(changes)
    return TICFinding(**values)


def test_tic_finding_validates_and_round_trips():
    finding = make_finding()
    assert finding.validate() == []
    restored = TICFinding.from_dict(finding.to_dict())
    assert restored.to_dict() == finding.to_dict()
    assert restored.digest() == finding.digest()
    assert validate_tic_finding(finding)["scientific_truth_established"] is False


def test_tic_finding_digest_is_deterministic_and_sensitive_to_payload():
    finding = make_finding()
    assert finding.digest() == finding.digest()
    changed = replace(finding, provenance={"source": "changed"})
    assert changed.digest() != finding.digest()


@pytest.mark.parametrize("changes, message", [
    ({"dataset_sha256": "not-a-hash"}, "dataset_sha256"),
    ({"created_at": "2026-12-23T12:00:00"}, "timezone"),
    ({"filtration": {"metric": "euclidean"}}, "filtration.construction"),
    ({"backend": {"name": "backend"}}, "backend.version"),
    ({"uncertainty": {"status": "UNKNOWN", "details": {"radius": 0.1}}}, "unknown uncertainty"),
    ({"interpretation_status": "PROVEN"}, "interpretation_status"),
    ({"observation_refs": ("same", "same")}, "duplicate"),
])
def test_tic_finding_rejects_malformed_contract(changes, message):
    errors = make_finding(**changes).validate()
    assert any(message in error for error in errors)


def test_tic_finding_rejects_nonfinite_json_payload():
    finding = make_finding(provenance={"invalid": float("nan")})
    assert any("finite JSON-compatible" in error for error in finding.validate())


def test_tic_finding_does_not_allow_formal_status_without_evidence():
    finding = make_finding(evidence_refs=(), interpretation_status="FORMALLY_VERIFIED")
    assert any("evidence_refs are required" in error for error in finding.validate())


def test_tic_finding_keeps_unknown_uncertainty_explicit():
    finding = make_finding(uncertainty={"status": "UNKNOWN", "details": None})
    assert finding.validate() == []
    assert finding.to_dict()["uncertainty"]["status"] == "UNKNOWN"


def test_from_dict_fails_closed_on_invalid_record():
    raw = make_finding().to_dict()
    raw["schema"] = "imia.tic-finding.v0"
    with pytest.raises(ValueError, match="unsupported TIC finding schema"):
        TICFinding.from_dict(raw)
