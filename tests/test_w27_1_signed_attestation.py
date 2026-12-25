from __future__ import annotations

import copy
import hashlib
import json

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_1_signed_attestation import (
    SignedAttestationError,
    create_signed_reproduction_attestation,
    verify_signed_reproduction_attestation,
)


def _seal(record: dict, field: str) -> dict:
    record[field] = hashlib.sha256(
        json.dumps(record, sort_keys=True, separators=(",", ":"),
                   ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()
    return record


def _fixtures() -> tuple[dict, dict]:
    snapshot = _seal({
        "schema": "imia.w26-17-environment-snapshot.v1",
        "runtime": {"python_version": "3.12"},
        "lock_artifacts": {"requirements.lock": {"byte_count": 4, "sha256": "a" * 64}},
    }, "snapshot_sha256")
    evidence = _seal({
        "schema": "imia.w26-15-execution-evidence.v1",
        "package_sha256": "b" * 64,
        "release_id": "release-1",
        "manifest_sha256": "c" * 64,
        "evaluation_sha256": "d" * 64,
        "outcome": "completed_unassessed",
        "exit_code": 0,
    }, "evidence_sha256")
    return snapshot, evidence


def test_sign_and_verify_binds_snapshot_and_execution_evidence() -> None:
    private_key = Ed25519PrivateKey.generate()
    snapshot, evidence = _fixtures()
    attestation = create_signed_reproduction_attestation(
        environment_snapshot=snapshot, execution_evidence=evidence,
        private_key=private_key, key_id="independent-runner-key-01",
    )
    result = verify_signed_reproduction_attestation(
        attestation=attestation, environment_snapshot=snapshot,
        execution_evidence=evidence, trusted_public_key=private_key.public_key(),
        expected_key_id="independent-runner-key-01",
    )
    assert result["valid"] is True
    assert result["execution_authenticated_by_key"] is True
    assert result["key_owner_identity_authenticated"] is False
    assert result["scientific_truth_established"] is False


def test_changed_evidence_is_rejected() -> None:
    private_key = Ed25519PrivateKey.generate()
    snapshot, evidence = _fixtures()
    attestation = create_signed_reproduction_attestation(
        environment_snapshot=snapshot, execution_evidence=evidence,
        private_key=private_key, key_id="runner-key",
    )
    changed = copy.deepcopy(evidence)
    changed["outcome"] = "exact_reproduction"
    result = verify_signed_reproduction_attestation(
        attestation=attestation, environment_snapshot=snapshot,
        execution_evidence=changed, trusted_public_key=private_key.public_key(),
    )
    assert result["valid"] is False


def test_wrong_key_and_wrong_key_id_are_rejected() -> None:
    private_key = Ed25519PrivateKey.generate()
    snapshot, evidence = _fixtures()
    attestation = create_signed_reproduction_attestation(
        environment_snapshot=snapshot, execution_evidence=evidence,
        private_key=private_key, key_id="runner-key",
    )
    result = verify_signed_reproduction_attestation(
        attestation=attestation, environment_snapshot=snapshot,
        execution_evidence=evidence,
        trusted_public_key=Ed25519PrivateKey.generate().public_key(),
        expected_key_id="other-runner",
    )
    assert result["valid"] is False


def test_tampered_signature_is_rejected() -> None:
    private_key = Ed25519PrivateKey.generate()
    snapshot, evidence = _fixtures()
    attestation = create_signed_reproduction_attestation(
        environment_snapshot=snapshot, execution_evidence=evidence,
        private_key=private_key, key_id="runner-key",
    )
    tampered = dict(attestation)
    tampered["signature_base64"] = "A" * len(tampered["signature_base64"])
    result = verify_signed_reproduction_attestation(
        attestation=tampered, environment_snapshot=snapshot,
        execution_evidence=evidence, trusted_public_key=private_key.public_key(),
    )
    assert result["valid"] is False


def test_malformed_record_digest_fails_before_signing() -> None:
    snapshot, evidence = _fixtures()
    evidence["exit_code"] = 1
    with pytest.raises(SignedAttestationError, match="execution evidence digest"):
        create_signed_reproduction_attestation(
            environment_snapshot=snapshot, execution_evidence=evidence,
            private_key=Ed25519PrivateKey.generate(), key_id="runner-key",
        )
