import pytest

from imia.formal_verification import register_formal_check
from imia.proof_registry import Assumption, Claim, Dependency, ProofRegistry
from imia.prerequisite_audit import audit_theorem_prerequisites
from imia.theorem_traceability import register_theorem_claim_mapping


def _registry(assumption_status="ACTIVE", include_edges=True):
    registry = ProofRegistry(
        claims=[
            Claim("base", "Base proposition", "SUPPORTED"),
            Claim("target", "Target proposition", "PROPOSED"),
        ],
        assumptions=[Assumption("A1", "Explicit hypothesis", assumption_status)],
        dependencies=(
            [Dependency("A1", "target"), Dependency("base", "target")]
            if include_edges else []
        ),
    )
    record = {
        "theorem_name": "IMIA.target",
        "theorem_statement": "Target proposition",
        "proof_artifact": {"sha256": "c" * 64},
        "execution": {"formal_check_status": "FORMAL_CHECK_PASSED"},
    }
    return register_formal_check(
        registry, "target", record, evidence_id="lean-target"
    )


def _approved(registry):
    return register_theorem_claim_mapping(
        registry,
        review_id="mapping-target",
        claim_id="target",
        formal_check_id="lean-target",
        decision="APPROVED",
        reviewer="reviewer",
        review_record_id="review-001",
        mapping_rationale="Reviewed exact proposition and formal declaration.",
        assumption_ids=("A1",),
    )


def test_clear_prerequisites_produce_clear_non_mutating_audit():
    registry = _approved(_registry())
    before = registry.to_dict()
    report = audit_theorem_prerequisites(
        registry,
        claim_id="target",
        formal_check_id="lean-target",
        required_assumption_ids=("A1",),
        required_claim_ids=("base",),
    )
    assert report["prerequisites_clear"] is True
    assert report["findings"] == []
    assert report["mutated"] is False
    assert registry.to_dict() == before


def test_missing_assumption_and_dependency_edges_are_reported():
    registry = _approved(_registry(include_edges=False))
    report = audit_theorem_prerequisites(
        registry,
        claim_id="target",
        formal_check_id="lean-target",
        required_assumption_ids=("A1", "missing-A"),
        required_claim_ids=("base",),
    )
    assert report["missing_assumption_ids"] == ["missing-A"]
    assert report["missing_assumption_edges"] == [["A1", "target"]]
    assert report["missing_claim_edges"] == [["base", "target"]]
    assert "MISSING_ASSUMPTION_REGISTRATION" in report["findings"]
    assert "MISSING_ASSUMPTION_DEPENDENCY_EDGE" in report["findings"]
    assert "MISSING_CLAIM_DEPENDENCY_EDGE" in report["findings"]


def test_inactive_assumption_and_unaccepted_claim_prerequisite_are_reported():
    registry = _registry(assumption_status="CHALLENGED")
    report = audit_theorem_prerequisites(
        registry,
        claim_id="target",
        formal_check_id="lean-target",
        required_assumption_ids=("A1",),
        required_claim_ids=("target",),
    )
    assert report["inactive_assumption_ids"] == ["A1"]
    assert report["non_supported_claim_ids"] == ["target"]
    assert "INACTIVE_ASSUMPTION" in report["findings"]
    assert "UNSUPPORTED_CLAIM_PREREQUISITE" in report["findings"]


def test_unapproved_traceability_and_failed_check_block_clear_result():
    registry = _registry()
    report = audit_theorem_prerequisites(
        registry, claim_id="target", formal_check_id="lean-target"
    )
    assert "TRACEABILITY_NOT_APPROVED" in report["findings"]
    assert report["prerequisites_clear"] is False


def test_dependency_cycles_are_reported():
    registry = _approved(_registry())
    registry.dependencies.append(Dependency("target", "base"))
    report = audit_theorem_prerequisites(
        registry,
        claim_id="target",
        formal_check_id="lean-target",
        required_assumption_ids=("A1",),
        required_claim_ids=("base",),
    )
    assert report["dependency_cycles"] == [["base", "target"]]
    assert "DEPENDENCY_CYCLE" in report["findings"]


def test_unknown_claim_check_mismatch_and_duplicate_inputs_rejected():
    registry = _registry()
    with pytest.raises(KeyError, match="unknown claim"):
        audit_theorem_prerequisites(
            registry, claim_id="missing", formal_check_id="lean-target"
        )
    with pytest.raises(ValueError, match="not linked"):
        audit_theorem_prerequisites(
            registry, claim_id="base", formal_check_id="lean-target"
        )
    with pytest.raises(ValueError, match="must be unique"):
        audit_theorem_prerequisites(
            registry,
            claim_id="target",
            formal_check_id="lean-target",
            required_assumption_ids=("A1", "A1"),
        )
