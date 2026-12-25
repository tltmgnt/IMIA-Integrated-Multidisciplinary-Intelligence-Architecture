from __future__ import annotations

import base64
import hashlib
import json

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_9_witnessed_recovery_evidence import (
    BUNDLE_SCHEMA, _canonical, _report_digest, build_witnessed_recovery_evidence,
    create_witness_attestation,
)
from imia.w27_10_witness_key_registry import (
    WitnessRegistryError, create_signed_witness_registry,
    verify_signed_witness_registry, verify_evidence_with_witness_registry,
)


def _fixture(revoked_at=None):
    authority = Ed25519PrivateKey.generate()
    witness_keys = {name: Ed25519PrivateKey.generate() for name in ("w-a", "w-b")}
    archive_sha = "a" * 64
    report_body = {"schema": "imia.w27-8-recovery-drill-report.v1",
                   "archive_sha256": archive_sha, "observed_high_watermark": 3, "passed": True}
    report = dict(report_body, report_sha256=hashlib.sha256(
        json.dumps(report_body, sort_keys=True, separators=(",", ":"),
                   ensure_ascii=False, allow_nan=False).encode()).hexdigest())
    retention = {"schema": "imia.external-retention-evidence.v1", "object_sha256": archive_sha,
        "retention_mode": "WORM", "provider": "provider", "account_or_tenant": "tenant",
        "object_locator": "vault://archive", "administration_domain": "retention.example",
        "retention_until": "2030-01-01T00:00:00Z", "observed_at": "2026-12-25T10:00:00Z",
        "evidence_reference": "retention-record"}
    monotonic = {"schema": "imia.monotonic-high-water-evidence.v1", "sequence": 3,
        "snapshot_sha256": "b" * 64, "source_id": "counter-1",
        "administration_domain": "counter.example", "observed_at": "2026-12-25T10:01:00Z",
        "evidence_reference": "counter-record"}
    project_domain = "project.example"
    core = {"schema": BUNDLE_SCHEMA, "drill_report_sha256": _report_digest(report),
        "retention_evidence": retention, "monotonic_evidence": monotonic,
        "project_administration_domain": project_domain,
        "limitations": {"external_claims_independently_authenticated": False,
            "trusted_time_established": False, "real_world_rehearsal_execution_proven": False,
            "witness_identity_established": False}}
    core_sha = hashlib.sha256(_canonical(core)).hexdigest()
    attestations = []
    entries = []
    for index, (wid, private) in enumerate(witness_keys.items(), start=1):
        domain = f"witness-{index}.example"
        observed = "2026-12-25T10:02:00Z"
        attestations.append(create_witness_attestation(bundle_sha256=core_sha,
            witness_id=wid, role="independent_observer", observed_at=observed,
            administration_domain=domain, signing_private_key=private))
        raw = private.public_key().public_bytes(serialization.Encoding.Raw,
                                                serialization.PublicFormat.Raw)
        entries.append({"witness_id": wid, "role": "independent_observer",
            "administration_domain": domain, "public_key": base64.b64encode(raw).decode(),
            "key_fingerprint": hashlib.sha256(raw).hexdigest(),
            "not_before": "2026-01-01T00:00:00Z", "status": "active",
            "revoked_at": None, "revocation_reason": None})
    bundle = build_witnessed_recovery_evidence(drill_report=report,
        retention_evidence=retention, monotonic_evidence=monotonic,
        witness_attestations=attestations,
        witness_public_keys={wid: key.public_key() for wid, key in witness_keys.items()},
        project_administration_domain=project_domain)
    if revoked_at:
        entries[0]["status"] = "revoked"
        entries[0]["revoked_at"] = revoked_at
        entries[0]["revocation_reason"] = "test revocation"
    registry = create_signed_witness_registry(registry_id="registry-1", generation=7,
        issued_at="2026-12-25T10:03:00Z", entries=entries,
        authority_private_key=authority)
    return authority, witness_keys, bundle, registry


def test_signed_registry_and_quorum_evidence_verify():
    authority, _, bundle, registry = _fixture()
    result = verify_evidence_with_witness_registry(bundle=bundle, registry=registry,
        authority_public_key=authority.public_key(), minimum_generation=7)
    assert result["valid"]
    assert result["registry_generation"] == 7
    assert result["trusted_time_established"] is False


def test_registry_signature_tampering_and_rollback_rejected():
    authority, _, _, registry = _fixture()
    tampered = dict(registry, generation=6)
    assert not verify_signed_witness_registry(registry=tampered,
        authority_public_key=authority.public_key())["valid"]
    assert not verify_signed_witness_registry(registry=registry,
        authority_public_key=authority.public_key(), minimum_generation=8)["valid"]


def test_revocation_blocks_attestations_at_or_after_revocation_but_allows_historical():
    authority, _, bundle, historical_registry = _fixture("2026-12-26T00:00:00Z")
    assert verify_evidence_with_witness_registry(bundle=bundle, registry=historical_registry,
        authority_public_key=authority.public_key())["valid"]
    authority2, _, bundle2, current_registry = _fixture("2026-12-25T10:01:00Z")
    result = verify_evidence_with_witness_registry(bundle=bundle2, registry=current_registry,
        authority_public_key=authority2.public_key())
    assert not result["valid"]
    assert any("revoked" in error for error in result["errors"])


def test_registry_rejects_duplicate_identity_and_invalid_key_fingerprint():
    authority, _, _, registry = _fixture()
    entries = registry["entries"]
    with pytest.raises(WitnessRegistryError, match="duplicate witness ID"):
        create_signed_witness_registry(registry_id="duplicate", generation=8,
            issued_at="2026-12-25T10:03:00Z", entries=[entries[0], entries[0]],
            authority_private_key=authority)
    altered = dict(entries[0], key_fingerprint="0" * 64)
    with pytest.raises(WitnessRegistryError, match="fingerprint mismatch"):
        create_signed_witness_registry(registry_id="bad-key", generation=8,
            issued_at="2026-12-25T10:03:00Z", entries=[altered],
            authority_private_key=authority)


def test_unregistered_witness_and_wrong_registry_authority_fail():
    authority, _, bundle, registry = _fixture()
    other = Ed25519PrivateKey.generate()
    assert not verify_evidence_with_witness_registry(bundle=bundle, registry=registry,
        authority_public_key=other.public_key())["valid"]
    stripped = dict(registry)
    stripped["entries"] = [registry["entries"][0]]
    # Re-signing a registry that omits a witness is permitted, but the bundle
    # must fail closed because its second witness is no longer registered.
    unsigned = {k: v for k, v in stripped.items()
                if k not in {"registry_sha256", "authority_signature"}}
    stripped["registry_sha256"] = hashlib.sha256(_canonical(unsigned)).hexdigest()
    signed = dict(unsigned, registry_sha256=stripped["registry_sha256"])
    stripped["authority_signature"] = base64.b64encode(authority.sign(_canonical(signed))).decode()
    result = verify_evidence_with_witness_registry(bundle=bundle, registry=stripped,
        authority_public_key=authority.public_key())
    assert not result["valid"]
    assert any("not present" in error for error in result["errors"])
