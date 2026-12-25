from __future__ import annotations
import base64, copy, hashlib, json
import pytest
pytest.importorskip("cryptography")
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from imia.w27_1_signed_attestation import create_signed_reproduction_attestation
from imia.w27_2_key_trust_policy import TRUST_POLICY_SCHEMA, verify_with_trust_policy
def fixtures():
    private = Ed25519PrivateKey.generate()
    snapshot = {"schema": "snapshot", "runtime": {"python": "3.12"}, "lock_artifacts": {}}
    snapshot["snapshot_sha256"] = hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()).hexdigest()
    evidence = {"schema": "evidence", "package_sha256": "a"*64, "release_id": "r1", "manifest_sha256": "b"*64, "evaluation_sha256": "c"*64, "outcome": "completed_unassessed", "exit_code": 0}
    evidence["evidence_sha256"] = hashlib.sha256(json.dumps(evidence, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()).hexdigest()
    att = create_signed_reproduction_attestation(environment_snapshot=snapshot, execution_evidence=evidence, private_key=private, key_id="runner-1")
    raw = private.public_key().public_bytes(encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw)
    policy = {"schema": TRUST_POLICY_SCHEMA, "policy_id": "policy-1", "keys": [{"key_id": "runner-1", "algorithm": "Ed25519", "public_key_base64": base64.b64encode(raw).decode(), "scopes": ["reproduction_attestation"], "not_before": "2026-01-01T00:00:00Z", "not_after": "2027-01-01T00:00:00Z", "revoked_at": None}]}
    return att, snapshot, evidence, policy
def verify(att, snap, evidence, policy, time="2026-12-25T12:00:00Z"):
    return verify_with_trust_policy(attestation=att, environment_snapshot=snap, execution_evidence=evidence, trust_policy=policy, verification_time=time)
def test_valid_registry_entry_authorizes_signature():
    att, snap, ev, policy = fixtures(); result = verify(att, snap, ev, policy)
    assert result["valid"] and result["key_authorized_by_supplied_policy"]
    assert result["trust_policy_publisher_authenticated"] is False
    assert result["scientific_truth_established"] is False
@pytest.mark.parametrize("field,value,phrase", [("revoked_at","2026-12-25T11:00:00Z","revoked"), ("not_before","2026-12-26T00:00:00Z","not yet valid"), ("not_after","2026-12-25T12:00:00Z","expired"), ("scopes",["other"],"not authorized")])
def test_policy_constraints_fail_closed(field, value, phrase):
    att, snap, ev, policy = fixtures(); policy = copy.deepcopy(policy); policy["keys"][0][field] = value
    result = verify(att, snap, ev, policy)
    assert not result["valid"] and phrase in result["errors"][0]
def test_duplicate_key_identifiers_fail_closed():
    att, snap, ev, policy = fixtures(); policy["keys"].append(copy.deepcopy(policy["keys"][0]))
    result = verify(att, snap, ev, policy)
    assert not result["valid"] and "exactly one" in result["errors"][0]
def test_naive_verification_time_is_rejected():
    att, snap, ev, policy = fixtures(); result = verify(att, snap, ev, policy, "2026-12-25T12:00:00")
    assert not result["valid"] and "timezone" in result["errors"][0]
def test_wrong_registry_key_cannot_verify_signature():
    att, snap, ev, policy = fixtures(); other = Ed25519PrivateKey.generate().public_key().public_bytes(encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw)
    policy["keys"][0]["public_key_base64"] = base64.b64encode(other).decode()
    result = verify(att, snap, ev, policy)
    assert not result["valid"] and "signature" in " ".join(result["errors"]).lower()
