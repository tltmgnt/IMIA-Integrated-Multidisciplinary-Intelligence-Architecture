import hashlib
import json
import pytest

from imia.g6_registry_binding import attach_execution
from imia.proof_registry import Claim, ProofRegistry


def record(status="LEAN_ACCEPTED", claim="c1", proposition="P"):
    p = {
        "schema": "imia.g6.candidate-execution.v1",
        "candidate_id": "candidate-1", "target_claim_id": claim,
        "theorem_name": "example", "source_sha256": "a" * 64,
        "proposition": proposition, "status": status,
        "proof_registry_mutated": False, "claim_promoted": False,
        "proof_validity": "NOT_ASSESSED",
    }
    digest = hashlib.sha256(json.dumps(p, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"payload": p, "sha256": digest}


@pytest.mark.parametrize("status,expected", [
    ("LEAN_ACCEPTED", "FORMAL_CHECK_PASSED"),
    ("LEAN_REJECTED", "FORMAL_CHECK_FAILED"),
    ("TIMEOUT", "FORMAL_CHECK_NOT_RUN"),
])
def test_attach_without_promotion(status, expected):
    original = ProofRegistry(claims=[Claim("c1", "P")])
    updated = attach_execution(original, record(status))
    assert original.formal_checks == []
    assert updated.claims == original.claims
    assert updated.formal_checks[0].formal_check_status == expected
    assert updated.validate() == []
    assert len(attach_execution(updated, record(status)).formal_checks) == 1
    assert ProofRegistry.from_dict(updated.to_dict()).to_dict() == updated.to_dict()


def test_reject_mismatch_and_tampering():
    registry = ProofRegistry(claims=[Claim("c1", "P")])
    with pytest.raises(ValueError, match="unknown target"):
        attach_execution(registry, record(claim="other"))
    with pytest.raises(ValueError, match="statement mismatch"):
        attach_execution(registry, record(proposition="Q"))
    bad = record()
    bad["payload"]["candidate_id"] = "changed"
    with pytest.raises(ValueError, match="digest mismatch"):
        attach_execution(registry, bad)


def test_invalid_registry_rejected():
    registry = ProofRegistry(claims=[Claim("c1", "P"), Claim("c1", "P")])
    with pytest.raises(ValueError, match="invalid registry"):
        attach_execution(registry, record())
