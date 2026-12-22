from datetime import datetime, timezone, timedelta
import pytest
from imia.federated_governance import FederationError, FederationRegistry

K1, K2, K3 = b"a" * 32, b"b" * 32, b"c" * 32
NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)

def federation(minimum=2):
    return FederationRegistry(trusted_institutions={
        "university-a": {"key": K1}, "lab-b": {"key": K2},
        "institute-c": {"key": K3}}, minimum_approvals=minimum)

def envelope(reg, institution, decision="APPROVE", claim="claim-1",
             artifact="sha256:artifact", issued=None):
    return reg.create_attestation(institution=institution, reviewer="reviewer-1",
        role="reviewer", claim_id=claim, artifact_digest=artifact,
        evidence_digest="sha256:evidence", decision=decision,
        issued_at=issued or NOW.isoformat())

def test_two_independent_institutions_meet_quorum():
    reg = federation()
    for institution in ("university-a", "lab-b"):
        reg.import_attestation(envelope(reg, institution), now=NOW)
    result = reg.resolve_claim("claim-1", "sha256:artifact")
    assert result["status"] == "FEDERATED_APPROVAL_THRESHOLD_MET"
    assert result["scientific_validity_established"] is False

def test_same_institution_counts_once():
    reg = federation()
    for _ in range(2):
        reg.import_attestation(envelope(reg, "university-a"), now=NOW)
    assert reg.resolve_claim("claim-1", "sha256:artifact")["status"] == "INSUFFICIENT_INDEPENDENT_REVIEWS"

def test_cross_institution_disagreement():
    reg = federation()
    reg.import_attestation(envelope(reg, "university-a"), now=NOW)
    reg.import_attestation(envelope(reg, "lab-b", "REJECT"), now=NOW)
    assert reg.resolve_claim("claim-1", "sha256:artifact")["status"] == "CROSS_INSTITUTION_DISAGREEMENT"

def test_invalid_signature_rejected():
    reg = federation()
    item = envelope(reg, "university-a"); item["signature"] = "0" * 64
    with pytest.raises(PermissionError): reg.import_attestation(item, now=NOW)

def test_stale_key_version_rejected_after_rotation():
    reg = federation(); item = envelope(reg, "university-a")
    reg.register_institution("university-a", b"d" * 32)
    with pytest.raises(PermissionError): reg.import_attestation(item, now=NOW)

def test_revoked_institution_cannot_import():
    reg = federation(); item = envelope(reg, "university-a")
    reg.revoke_institution("university-a")
    with pytest.raises(PermissionError): reg.import_attestation(item, now=NOW)

def test_conflict_of_interest_blocks_attestation():
    reg = federation(); reg.disclose_conflict("university-a", "claim-1")
    with pytest.raises(PermissionError): envelope(reg, "university-a")

def test_expired_and_future_attestations_rejected():
    reg = federation()
    old = (NOW - timedelta(days=500)).isoformat()
    with pytest.raises(FederationError): reg.import_attestation(envelope(reg, "university-a", issued=old), now=NOW)
    future = (NOW + timedelta(days=1)).isoformat()
    with pytest.raises(FederationError): reg.import_attestation(envelope(reg, "university-a", issued=future), now=NOW)

def test_claim_and_artifact_binding_enforced():
    reg = federation()
    with pytest.raises(FederationError): reg.import_attestation(envelope(reg, "university-a"), expected_claim="other", now=NOW)
    with pytest.raises(FederationError): reg.import_attestation(envelope(reg, "university-a"), expected_artifact_digest="other", now=NOW)

def test_exchange_bundle_digest_detects_mutation():
    reg = federation(); reg.import_attestation(envelope(reg, "university-a"), now=NOW)
    bundle = reg.exchange_bundle("claim-1")
    assert reg.verify_exchange_bundle(bundle)["valid"]
    bundle["attestations"].clear()
    with pytest.raises(FederationError): reg.verify_exchange_bundle(bundle)

def test_duplicate_attestation_rejected():
    reg = federation(); item = envelope(reg, "university-a")
    reg.import_attestation(item, now=NOW)
    with pytest.raises(FederationError): reg.import_attestation(item, now=NOW)

def test_institution_role_is_enforced():
    reg = federation(); item = envelope(reg, "university-a")
    item["payload"]["role"] = "administrator"
    item["signature"] = reg._sign(item["payload"], K1)
    with pytest.raises(PermissionError): reg.import_attestation(item, now=NOW)
