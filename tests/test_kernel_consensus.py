from imia.kernel_consensus import reconcile_kernel_consensus, register_kernel_consensus
from imia.proof_registry import Claim, ProofRegistry


def record(env, axioms=None, version="Lean 4.15.0", source="a"*64, dep="b"*64, status="FORMAL_CHECK_PASSED"):
    return {
        "environment_id": env,
        "source_sha256": source,
        "execution": {"formal_check_status": status},
        "toolchain_inventory": {"lean": {"version": version}},
        "dependencies": [{"path": "lake-manifest.json", "sha256": dep}],
        "axiom_audit": {"status": "AXIOM_AUDIT_COMPLETE",
                        "axioms": axioms if axioms is not None else ["propext"],
                        "audit_sha256": "c"*64},
    }


def test_three_environment_consensus():
    result = reconcile_kernel_consensus([record("a"), record("b"), record("c")])
    assert result["status"] == "KERNEL_CONSENSUS_MATCH"
    assert result["quorum"]["satisfied"]


def test_axiom_disagreement_is_detected():
    result = reconcile_kernel_consensus([record("a"), record("b"), record("c", ["propext", "Classical.choice"])])
    assert result["status"] == "AXIOM_SET_DISAGREEMENT"
    assert "Classical.choice" in result["axiom_reconciliation"]["symmetric_difference"]


def test_environment_drift_is_detected():
    result = reconcile_kernel_consensus([record("a"), record("b", version="Lean 4.16.0"), record("c")])
    assert result["status"] == "ENVIRONMENT_DRIFT"


def test_source_disagreement_is_detected():
    result = reconcile_kernel_consensus([record("a"), record("b"), record("c", source="d"*64)])
    assert result["status"] == "SOURCE_DISAGREEMENT"


def test_kernel_failure_prevents_consensus():
    result = reconcile_kernel_consensus([record("a"), record("b", status="FORMAL_CHECK_FAILED"), record("c")])
    assert result["status"] == "KERNEL_CHECK_DISAGREEMENT"


def test_missing_axiom_audit_is_incomplete():
    third = record("c")
    third["axiom_audit"]["status"] = "AXIOM_AUDIT_UNPARSED"
    result = reconcile_kernel_consensus([record("a"), record("b"), third])
    assert result["status"] == "CONSENSUS_INCOMPLETE"


def test_quorum_and_duplicate_environment_rejected():
    import pytest
    with pytest.raises(ValueError):
        reconcile_kernel_consensus([record("a"), record("b")])
    with pytest.raises(ValueError):
        reconcile_kernel_consensus([record("a"), record("a"), record("c")])


def test_registry_round_trip_and_no_claim_promotion():
    consensus = reconcile_kernel_consensus([record("a"), record("b"), record("c")])
    registry = ProofRegistry(claims=[Claim(id="C1", statement="Theorem claim")])
    updated = register_kernel_consensus(registry, evidence_id="KC1", consensus=consensus)
    restored = ProofRegistry.from_dict(updated.to_dict())
    assert restored.kernel_consensus[0].status == "KERNEL_CONSENSUS_MATCH"
    assert restored.claims[0].status == "PROPOSED"


def test_registry_rejects_duplicate_environment_ids():
    from imia.proof_registry import KernelConsensusEvidence
    registry = ProofRegistry(kernel_consensus=[KernelConsensusEvidence(
        id="K", status="KERNEL_CONSENSUS_MATCH", environment_ids=("same", "same"),
        source_sha256="a"*64, consensus_sha256="b"*64)])
    assert any("distinct environment" in e for e in registry.validate())
