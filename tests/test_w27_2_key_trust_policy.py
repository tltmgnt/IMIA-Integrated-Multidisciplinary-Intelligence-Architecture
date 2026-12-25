from __future__ import annotations

import base64
import copy
import hashlib
import json

import pytest

pytest.importorskip("cryptography")

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_1_signed_attestation import create_signed_reproduction_attestation
from imia.w27_2_key_trust_policy import TRUST_POLICY_SCHEMA, verify_with_trust_policy


def fixtures():
    private = Ed25519PrivateKey.generate()
    snapshot = {"schema": "snapshot", "runtime": {"python": "3.12"}, "lock_artifacts": {}}
    snapshot["snapshot_sha256"] = hashlib.sha256(
        json.dumps(
            snapshot,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode()
    ).hexdigest()
    evidence = {
        "schema": "evidence",
        "package_sha256": "a" * 64,
        "release_id": "r1",
        "manifest_sha256": "b" * 64,
        "evaluation_sha256": "c" * 64,
        "outcome": "completed_unassessed",
        "exit_code": 0,
    }
    evidence["evidence_sha256"] = hashlib.sha256(
        json.dumps(
            evidence,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode()
    ).hexdigest()
    attestation = create_signed_reproduction_attestation(
        environment_snapshot=snapshot,
        execution_evidence=evidence,
        private_key=private,
        key_id="runner-1",
    )
    raw = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    policy = {
        "schema": TRUST_POLICY_SCHEMA,
        "policy_id": "policy-1",
        "keys": [
            {
                "key_id": "runner-1",
                "algorithm": "Ed25519",
                "public_key_base64": base64.b64encode(raw).decode("ascii"),
                "scopes": ["reproduction_attestation"],
                "not_before": "2026-01-01T00:00:00Z",
                "not_after": "2027-01-01T00:00:00Z",
                "revoked_at": None,
            }
        ],
    }
    return attestation, snapshot, evidence, policy


def verify(attestation, snapshot, evidence, policy, time="2026-12-25T12:00:00Z"):
    return verify_with_trust_policy(
        attestation=attestation,
        environment_snapshot=snapshot,
        execution_evidence=evidence,
        trust_policy=policy,
        verification_time=time,
    )


def test_valid_registry_entry_authorizes_signature():
    attestation, snapshot, evidence, policy = fixtures()
    result = verify(attestation, snapshot, evidence, policy)

    assert result["valid"]
    assert result["key_authorized_by_supplied_policy"]
    assert result["signature_valid"]
    assert result["trust_policy_publisher_authenticated"] is False
    assert result["scientific_truth_established"] is False


def test_authorized_key_is_reported_separately_from_invalid_signature():
    attestation, snapshot, evidence, policy = fixtures()
    attestation["signature_base64"] = base64.b64encode(b"x" * 64).decode("ascii")
    result = verify(attestation, snapshot, evidence, policy)

    assert not result["valid"]
    assert result["key_authorized_by_supplied_policy"]
    assert not result["signature_valid"]


@pytest.mark.parametrize(
    ("field", "value", "phrase"),
    [
        ("revoked_at", "2026-12-25T11:00:00Z", "revoked"),
        ("not_before", "2026-12-26T00:00:00Z", "not yet valid"),
        ("not_after", "2026-12-25T12:00:00Z", "expired"),
        ("scopes", ["other"], "not authorized"),
    ],
)
def test_policy_constraints_fail_closed(field, value, phrase):
    attestation, snapshot, evidence, policy = fixtures()
    policy = copy.deepcopy(policy)
    policy["keys"][0][field] = value

    result = verify(attestation, snapshot, evidence, policy)

    assert not result["valid"]
    assert not result["key_authorized_by_supplied_policy"]
    assert phrase in result["errors"][0]


def test_duplicate_key_identifiers_fail_closed():
    attestation, snapshot, evidence, policy = fixtures()
    policy["keys"].append(copy.deepcopy(policy["keys"][0]))

    result = verify(attestation, snapshot, evidence, policy)

    assert not result["valid"]
    assert "unique" in result["errors"][0]


def test_duplicate_unrequested_key_identifiers_fail_closed():
    attestation, snapshot, evidence, policy = fixtures()
    duplicate = copy.deepcopy(policy["keys"][0])
    duplicate["key_id"] = "other-key"
    policy["keys"].append(duplicate)
    policy["keys"].append(copy.deepcopy(duplicate))

    result = verify(attestation, snapshot, evidence, policy)

    assert not result["valid"]
    assert "unique" in result["errors"][0]


@pytest.mark.parametrize("bad_entry", [None, [], "not-an-entry", {"key_id": ""}, {}])
def test_malformed_registry_entries_fail_closed(bad_entry):
    attestation, snapshot, evidence, policy = fixtures()
    policy["keys"].append(bad_entry)

    result = verify(attestation, snapshot, evidence, policy)

    assert not result["valid"]
    assert not result["key_authorized_by_supplied_policy"]


def test_missing_policy_identifier_fails_closed():
    attestation, snapshot, evidence, policy = fixtures()
    policy.pop("policy_id")

    result = verify(attestation, snapshot, evidence, policy)

    assert not result["valid"]
    assert "policy_id" in result["errors"][0]


def test_naive_verification_time_is_rejected():
    attestation, snapshot, evidence, policy = fixtures()

    result = verify(attestation, snapshot, evidence, policy, "2026-12-25T12:00:00")

    assert not result["valid"]
    assert "timezone" in result["errors"][0]


def test_invalid_validity_interval_is_rejected():
    attestation, snapshot, evidence, policy = fixtures()
    policy["keys"][0]["not_before"] = "2027-01-01T00:00:00Z"

    result = verify(attestation, snapshot, evidence, policy)

    assert not result["valid"]
    assert "increasing" in result["errors"][0]


def test_revocation_after_verification_time_does_not_revoke_yet():
    attestation, snapshot, evidence, policy = fixtures()
    policy["keys"][0]["revoked_at"] = "2026-12-26T00:00:00Z"

    result = verify(attestation, snapshot, evidence, policy)

    assert result["valid"]


def test_wrong_registry_key_cannot_verify_signature():
    attestation, snapshot, evidence, policy = fixtures()
    other_key = Ed25519PrivateKey.generate().public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    policy["keys"][0]["public_key_base64"] = base64.b64encode(other_key).decode("ascii")

    result = verify(attestation, snapshot, evidence, policy)

    assert not result["valid"]
    assert result["key_authorized_by_supplied_policy"]
    assert not result["signature_valid"]
    assert "signature" in " ".join(result["errors"]).lower()


@pytest.mark.parametrize(
    ("encoded", "phrase"),
    [
        ("not-base64!", "base64"),
        (base64.b64encode(b"x" * 31).decode("ascii"), "32 bytes"),
    ],
)
def test_invalid_public_key_encoding_fails_closed(encoded, phrase):
    attestation, snapshot, evidence, policy = fixtures()
    policy["keys"][0]["public_key_base64"] = encoded

    result = verify(attestation, snapshot, evidence, policy)

    assert not result["valid"]
    assert phrase in result["errors"][0]
