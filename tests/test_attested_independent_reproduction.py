import json
from hashlib import sha256

from imia.independent_reproduction import (
    compare_attested_independent_runs,
    register_independent_reproduction,
    sign_run_attestation,
)
from imia.proof_registry import Claim, ProofRegistry

KEY_A = "A" * 40
KEY_B = "B" * 40


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def report(*, environment_fingerprint="1" * 64, axioms=None):
    audit = {
        "status": "AXIOM_AUDIT_COMPLETE",
        "source_sha256": "a" * 64,
        "axioms": list(axioms or []),
        "axiom_set_complete": True,
    }
    audit["audit_sha256"] = digest(audit)
    return {
        "source_sha256": "a" * 64,
        "execution": {"formal_check_status": "FORMAL_CHECK_PASSED"},
        "toolchain_inventory": {"lean": {"version": "Lean 4.15.0"}},
        "dependencies": [{"path": "lake-manifest.json", "sha256": "b" * 64}],
        "axiom_audit": audit,
        "environment_attestation": {
            "isolation_attested": True,
            "environment_fingerprint_sha256": environment_fingerprint,
        },
    }


def signed(runner, env, key_id, secret, *, challenge="campaign-32", env_fingerprint=None, axioms=None):
    fingerprint = env_fingerprint or (("1" if env == "env-a" else "2") * 64)
    return sign_run_attestation(
        report(environment_fingerprint=fingerprint, axioms=axioms),
        runner_id=runner, environment_id=env, key_id=key_id,
        secret=secret, challenge_id=challenge,
    )


def compare(a=None, b=None):
    return compare_attested_independent_runs(
        a or signed("runner-a", "env-a", "key-a", KEY_A),
        b or signed("runner-b", "env-b", "key-b", KEY_B),
        trusted_keys={"key-a": KEY_A, "key-b": KEY_B},
        challenge_id="campaign-32",
    )


def test_signed_independent_runs_match():
    result = compare()
    assert result["status"] == "INDEPENDENT_REPRODUCTION_MATCH"
    assert result["attestations_verified"] is True
    assert result["automatic_claim_promotion"] is False


def test_tampered_report_signature_is_rejected():
    altered = signed("runner-b", "env-b", "key-b", KEY_B)
    altered["report"]["source_sha256"] = "c" * 64
    assert compare(b=altered)["status"] == "ATTESTATION_INVALID"


def test_same_runner_or_trust_key_is_not_independent():
    result = compare(b=signed("runner-a", "env-b", "key-a", KEY_A))
    assert result["status"] == "INDEPENDENCE_NOT_ESTABLISHED"


def test_same_environment_fingerprint_is_not_independent():
    result = compare(
        a=signed("runner-a", "env-a", "key-a", KEY_A, env_fingerprint="f" * 64),
        b=signed("runner-b", "env-b", "key-b", KEY_B, env_fingerprint="f" * 64),
    )
    assert result["status"] == "INDEPENDENCE_NOT_ESTABLISHED"


def test_challenge_replay_is_rejected():
    replay = signed("runner-b", "env-b", "key-b", KEY_B, challenge="old-campaign")
    assert compare(b=replay)["status"] == "ATTESTATION_INVALID"


def test_axiom_set_disagreement_is_not_reproduction():
    result = compare(b=signed("runner-b", "env-b", "key-b", KEY_B, axioms=["Classical.choice"]))
    assert result["status"] == "AXIOM_SET_DISAGREEMENT"


def test_incomplete_or_tampered_axiom_audit_is_rejected():
    altered = signed("runner-b", "env-b", "key-b", KEY_B)
    altered["report"]["axiom_audit"]["axioms"] = ["sorry"]
    assert compare(b=altered)["status"] == "ATTESTATION_INVALID"


def test_registry_persists_independence_failure_without_claim_promotion():
    result = compare(b=signed("runner-a", "env-b", "key-a", KEY_A))
    registry = ProofRegistry(claims=[Claim(id="C1", statement="A proposition")])
    updated = register_independent_reproduction(
        registry, evidence_id="M32-R1", comparison=result
    )
    restored = ProofRegistry.from_dict(updated.to_dict())
    assert restored.independent_reproductions[0].status == "INDEPENDENCE_NOT_ESTABLISHED"
    assert restored.claims[0].status == "PROPOSED"
