from datetime import datetime, timezone

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.evidence import EvidenceRecord
from imia.tic_finding import TICFinding, canonical_finding_digest
from imia.tic_finding_evidence import validate_tic_finding_evidence


def make_registry(dataset_digest="a" * 64):
    registry = CampaignEvidenceRegistry()
    for evidence_id, evidence_type, metadata in (
        ("dataset-1", "dataset", {"sha256": dataset_digest}),
        ("observation-1", "measurement", {"instrument": "synthetic"}),
        ("source-1", "source", {}),
        ("calibration-1", "calibration", {"certificate": "fixture"}),
    ):
        registry.register_evidence(EvidenceRecord(
            evidence_id=evidence_id, source_id=f"source:{evidence_id}",
            locator=f"fixture://{evidence_id}", evidence_type=evidence_type,
            collected_at=datetime.now(timezone.utc).isoformat(),
            method="declared-fixture-method", metadata=metadata,
        ))
    return registry


def make_finding(**changes):
    payload = {"gaps": [{"id": "gap-1", "kind": "missing_relation"}]}
    values = dict(
        finding_id="finding-1", created_at="2026-12-23T12:00:00Z",
        observed_structure_ref="structure:observed",
        target_structure_ref="structure:target", dataset_ref="dataset-1",
        dataset_sha256="a" * 64, observation_refs=("observation-1",),
        filtration={"metric": "euclidean", "construction": "vietoris-rips", "max_dimension": 2},
        backend={"name": "imia-reference", "version": "1.0"},
        result={"payload": payload, "output_sha256": canonical_finding_digest(payload)},
        uncertainty={"status": "UNKNOWN", "details": None},
        evidence_refs=("dataset-1", "observation-1", "source-1", "calibration-1"),
        interpretation_status="CONTRADICTED_BY_EVIDENCE",
        provenance={"calibration_evidence_refs": ["calibration-1"]},
    )
    values.update(changes)
    return TICFinding(**values)


def test_resolves_dataset_observation_source_and_calibration_evidence():
    report = validate_tic_finding_evidence(make_finding(), make_registry())
    assert report["valid"] and report["dataset_digest_verified"]
    assert set(report["resolved_evidence"]) == {"dataset-1", "observation-1", "source-1", "calibration-1"}
    assert report["scientific_truth_established"] is False


def test_unresolved_reference_fails_closed():
    finding = make_finding(observation_refs=("absent-observation",), evidence_refs=("dataset-1", "source-1", "calibration-1"))
    report = validate_tic_finding_evidence(finding, make_registry())
    assert not report["valid"]
    assert "unresolved evidence reference: absent-observation" in report["errors"]


def test_dataset_digest_mismatch_fails_closed():
    report = validate_tic_finding_evidence(make_finding(dataset_sha256="b" * 64), make_registry())
    assert not report["valid"]
    assert "dataset digest does not match registered evidence metadata" in report["errors"]


def test_dataset_digest_must_be_declared():
    registry = make_registry()
    registry.evidence["dataset-1"].metadata = {}
    report = validate_tic_finding_evidence(make_finding(), registry)
    assert not report["valid"]
    assert "dataset evidence metadata must declare sha256 or content_sha256" in report["errors"]


def test_all_observation_and_dataset_refs_must_be_in_evidence_refs():
    report = validate_tic_finding_evidence(make_finding(evidence_refs=("source-1",)), make_registry())
    assert not report["valid"]
    assert any("must also appear in evidence_refs" in item for item in report["errors"])


def test_contradiction_is_preserved_not_promoted():
    finding = make_finding()
    report = validate_tic_finding_evidence(finding, make_registry())
    assert report["valid"] and finding.interpretation_status == "CONTRADICTED_BY_EVIDENCE"


def test_missing_calibration_reference_fails_closed():
    finding = make_finding(provenance={"calibration_evidence_refs": ["missing-calibration"]})
    report = validate_tic_finding_evidence(finding, make_registry())
    assert not report["valid"]
    assert "unresolved evidence reference: missing-calibration" in report["errors"]


def test_invalid_calibration_reference_shape_fails_closed():
    finding = make_finding(provenance={"calibration_evidence_refs": "calibration-1"})
    report = validate_tic_finding_evidence(finding, make_registry())
    assert not report["valid"]

def test_malformed_provenance_and_metadata_fail_closed_without_crashing():
    registry = make_registry()
    registry.evidence["dataset-1"].metadata = None
    finding = make_finding(provenance="not-an-object")
    report = validate_tic_finding_evidence(finding, registry)
    assert not report["valid"]
    assert any("provenance must be an object" in item for item in report["errors"])
    assert "dataset evidence metadata must declare sha256 or content_sha256" in report["errors"]
