from __future__ import annotations
import hashlib, json
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from imia.w27_9_witnessed_recovery_evidence import (
    WitnessedRecoveryEvidenceError, build_witnessed_recovery_evidence,
    create_witness_attestation, verify_witnessed_recovery_evidence,
    _canonical, _report_digest, BUNDLE_SCHEMA,
)

def _inputs():
    archive_sha = "a" * 64
    body = {"schema": "imia.w27-8-recovery-drill-report.v1", "archive_sha256": archive_sha,
            "observed_high_watermark": 4, "passed": True}
    report = dict(body, report_sha256=hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False, allow_nan=False).encode()).hexdigest())
    retention = {"schema": "imia.external-retention-evidence.v1", "object_sha256": archive_sha,
        "retention_mode": "OBJECT_LOCK_COMPLIANCE", "provider": "retention-provider", "account_or_tenant": "tenant-22",
        "object_locator": "vault://recovery/archive-4", "administration_domain": "retention-admin.example",
        "retention_until": "2030-01-01T00:00:00Z", "observed_at": "2026-12-25T12:00:00Z", "evidence_reference": "audit-record-1"}
    monotonic = {"schema": "imia.monotonic-high-water-evidence.v1", "sequence": 4, "snapshot_sha256": "b"*64,
        "source_id": "hsm-counter-1", "administration_domain": "monotonic-admin.example",
        "observed_at": "2026-12-25T12:01:00Z", "evidence_reference": "counter-proof-1"}
    keys = {name: Ed25519PrivateKey.generate() for name in ("witness-a", "witness-b")}
    return report, retention, monotonic, keys

def _bundle():
    report, retention, monotonic, keys = _inputs()
    core = {"schema": BUNDLE_SCHEMA, "drill_report_sha256": _report_digest(report), "retention_evidence": retention,
        "monotonic_evidence": monotonic, "project_administration_domain": "project-admin.example",
        "limitations": {"external_claims_independently_authenticated": False, "trusted_time_established": False,
            "real_world_rehearsal_execution_proven": False, "witness_identity_established": False}}
    digest = hashlib.sha256(_canonical(core)).hexdigest()
    statements = [create_witness_attestation(bundle_sha256=digest, witness_id=wid, role="independent_observer",
        observed_at=f"2026-12-25T12:0{i}:00Z", administration_domain=f"witness-{i}.example", signing_private_key=key)
        for i, (wid, key) in enumerate(keys.items(), 2)]
    bundle = build_witnessed_recovery_evidence(drill_report=report, retention_evidence=retention,
        monotonic_evidence=monotonic, witness_attestations=statements,
        witness_public_keys={wid: key.public_key() for wid, key in keys.items()},
        project_administration_domain="project-admin.example")
    return bundle, statements, keys, report, retention, monotonic

def test_valid_distinct_witness_quorum_builds_digest_bound_bundle():
    bundle, _, keys, *_ = _bundle()
    assert verify_witnessed_recovery_evidence(
        bundle=bundle,
        witness_public_keys={wid: key.public_key() for wid, key in keys.items()},
    )["valid"]
    assert bundle["real_world_rehearsal_execution_proven"] is False

def test_witness_signature_cannot_be_replayed_after_bundle_core_changes():
    _, statements, keys, report, retention, monotonic = _bundle()
    changed = dict(retention, object_locator="vault://different-object")
    with pytest.raises(WitnessedRecoveryEvidenceError, match="invalid witness signature"):
        build_witnessed_recovery_evidence(drill_report=report, retention_evidence=changed,
            monotonic_evidence=monotonic, witness_attestations=statements,
            witness_public_keys={wid: key.public_key() for wid, key in keys.items()},
            project_administration_domain="project-admin.example")

def test_duplicate_witness_administration_domain_is_rejected():
    report, retention, monotonic, keys = _inputs()
    core = {"schema": BUNDLE_SCHEMA, "drill_report_sha256": _report_digest(report), "retention_evidence": retention,
        "monotonic_evidence": monotonic, "project_administration_domain": "project-admin.example",
        "limitations": {"external_claims_independently_authenticated": False, "trusted_time_established": False,
            "real_world_rehearsal_execution_proven": False, "witness_identity_established": False}}
    digest = hashlib.sha256(_canonical(core)).hexdigest()
    statements = [create_witness_attestation(bundle_sha256=digest, witness_id=wid, role="independent_observer",
        observed_at="2026-12-25T12:00:00Z", administration_domain="same-witness-domain.example", signing_private_key=key)
        for wid, key in keys.items()]
    with pytest.raises(WitnessedRecoveryEvidenceError, match="distinct administration domains"):
        build_witnessed_recovery_evidence(drill_report=report, retention_evidence=retention,
            monotonic_evidence=monotonic, witness_attestations=statements,
            witness_public_keys={wid: key.public_key() for wid, key in keys.items()},
            project_administration_domain="project-admin.example")

def test_retention_digest_and_monotonic_sequence_are_checked():
    _, _, _, report, retention, monotonic = _bundle()
    with pytest.raises(WitnessedRecoveryEvidenceError, match="does not match"):
        build_witnessed_recovery_evidence(drill_report=report, retention_evidence=dict(retention, object_sha256="c"*64),
            monotonic_evidence=monotonic, witness_attestations=[], witness_public_keys={},
            project_administration_domain="project-admin.example")
    with pytest.raises(WitnessedRecoveryEvidenceError, match="below the W27.8"):
        build_witnessed_recovery_evidence(drill_report=report, retention_evidence=retention,
            monotonic_evidence=dict(monotonic, sequence=3), witness_attestations=[], witness_public_keys={},
            project_administration_domain="project-admin.example")

def test_bundle_tampering_is_detected():
    bundle, *_ = _bundle()
    bundle, _, keys, *_ = _bundle()
    public_keys = {wid: key.public_key() for wid, key in keys.items()}
    tampered = dict(bundle, witnesses=[])
    assert not verify_witnessed_recovery_evidence(
        bundle=tampered, witness_public_keys=public_keys
    )["valid"]
