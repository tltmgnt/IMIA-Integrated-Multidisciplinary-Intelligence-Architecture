import pytest

from imia.proof_dependency_impact import analyze_proof_dependency_impact
from imia.proof_registry import (
    AxiomAuditEvidence,
    Assumption,
    Claim,
    Dependency,
    FormalCheckEvidence,
    ProofRegistry,
    TheoremClaimTraceability,
)

H1 = "1" * 64
H2 = "2" * 64
H3 = "3" * 64


def registry():
    return ProofRegistry(
        claims=[
            Claim(id="C1", statement="Theorem one", status="SUPPORTED"),
            Claim(id="C2", statement="Downstream theorem", status="REPRODUCED"),
        ],
        assumptions=[Assumption(id="A1", statement="Continuity assumption")],
        dependencies=[Dependency("C1", "C2", "uses_result")],
        formal_checks=[
            FormalCheckEvidence(
                id="FC1", claim_id="C1", theorem_name="theorem_one",
                formal_check_status="FORMAL_CHECK_PASSED", artifact_sha256=H1,
                record={"proof_artifact": {"sha256": H1}},
            ),
            FormalCheckEvidence(
                id="FC2", claim_id="C2", theorem_name="theorem_two",
                formal_check_status="FORMAL_CHECK_PASSED", artifact_sha256=H2,
                record={"proof_artifact": {"sha256": H2}},
            ),
        ],
        traceability_reviews=[
            TheoremClaimTraceability(
                id="TR1", claim_id="C1", formal_check_id="FC1",
                decision="APPROVED", statement_match=True, reviewer="reviewer",
                review_record_id="review-1", mapping_rationale="Explicit mapping",
                assumption_ids=("A1",), artifact_sha256=H1,
            )
        ],
        axiom_audits=[
            AxiomAuditEvidence(
                id="AX1", formal_check_id="FC1", status="AXIOM_AUDIT_COMPLETE",
                source_sha256=H1, audit_sha256=H3, axioms=("Classical.choice",),
            )
        ],
    )


def change(kind, entity, *, change_kind="MODIFIED"):
    return {
        "change_id": "CH1", "entity_type": kind, "entity_id": entity,
        "change_kind": change_kind, "old_digest": H1 if change_kind != "ADDED" else None,
        "new_digest": H2, "reason": "test mutation",
    }


def test_assumption_change_reaches_linked_claim_and_proof_evidence():
    result = analyze_proof_dependency_impact(registry(), changes=[change("assumption", "A1")])
    assert result["impacted_claim_ids"] == ["C1"]
    assert result["impacted_formal_check_ids"] == ["FC1"]
    assert result["impacted_axiom_audit_ids"] == ["AX1"]
    assert [x["target_id"] for x in result["revalidation_plan"]] == ["C1", "FC1", "AX1"]


def test_axiom_change_finds_audits_that_use_axiom():
    result = analyze_proof_dependency_impact(registry(), changes=[change("axiom", "Classical.choice")])
    assert result["impacted_axiom_audit_ids"] == ["AX1"]
    assert result["impacted_formal_check_ids"] == ["FC1"]
    assert result["impacted_claim_ids"] == ["C1"]


def test_claim_change_propagates_to_downstream_claim():
    result = analyze_proof_dependency_impact(registry(), changes=[change("claim", "C1")])
    assert result["impacted_claim_ids"] == ["C1", "C2"]
    assert result["impacted_formal_check_ids"] == ["FC1", "FC2"]


def test_artifact_hash_change_finds_matching_formal_check():
    result = analyze_proof_dependency_impact(registry(), changes=[change("artifact", H1)])
    assert "FC1" in result["impacted_formal_check_ids"]
    assert "C1" in result["impacted_claim_ids"]


def test_registry_is_not_mutated():
    original = registry().to_dict()
    current = registry()
    analyze_proof_dependency_impact(current, changes=[change("assumption", "A1")])
    assert current.to_dict() == original


def test_dependency_cycle_is_reported_not_hidden():
    current = registry()
    current.dependencies.append(Dependency("C2", "C1", "cycle"))
    result = analyze_proof_dependency_impact(current, changes=[change("claim", "C1")])
    assert result["status"] == "IMPACT_ANALYSIS_HAS_CYCLES"
    assert result["dependency_cycles"] == ["C1", "C2"]


def test_added_change_does_not_require_old_digest():
    result = analyze_proof_dependency_impact(
        registry(), changes=[change("dependency", "C1->C2", change_kind="ADDED")]
    )
    assert result["status"] in {"IMPACT_ANALYSIS_COMPLETE", "IMPACT_ANALYSIS_HAS_CYCLES"}


def test_duplicate_change_ids_rejected():
    with pytest.raises(ValueError, match="duplicate change_id"):
        analyze_proof_dependency_impact(
            registry(), changes=[change("claim", "C1"), change("claim", "C2")]
        )


def test_invalid_digest_rejected():
    bad = change("claim", "C1")
    bad["new_digest"] = "not-a-digest"
    with pytest.raises(ValueError, match="new_digest"):
        analyze_proof_dependency_impact(registry(), changes=[bad])


def test_invalid_registry_rejected():
    current = registry()
    current.claims[0] = Claim(id="C1", statement="")
    with pytest.raises(ValueError, match="registry must validate"):
        analyze_proof_dependency_impact(current, changes=[change("claim", "C1")])


def test_empty_change_set_rejected():
    with pytest.raises(ValueError, match="at least one change"):
        analyze_proof_dependency_impact(registry(), changes=[])
