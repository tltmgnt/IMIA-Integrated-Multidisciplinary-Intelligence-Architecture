import pytest

from imia.contracts import Edge, Node, ScientificSystem
from imia.proof_registry import Assumption, Claim, Dependency, ProofRegistry
from imia.research_governance import (
    govern_claim_transition,
    reassess_dependency_change,
)


def registry():
    return ProofRegistry(
        claims=[
            Claim("lemma", "Base lemma", "SUPPORTED", ("e1",)),
            Claim("theorem", "Dependent theorem", "REPRODUCED", ("e2",)),
            Claim("independent", "Unrelated claim", "SUPPORTED", ("e3",)),
        ],
        assumptions=[Assumption("A1", "Declared assumption")],
        dependencies=[
            Dependency("A1", "lemma"),
            Dependency("lemma", "theorem"),
        ],
    )


def system(nodes, edges):
    return ScientificSystem(
        system_id="s",
        title="test",
        domain="mathematics",
        nodes=[Node(id=n, label=n) for n in nodes],
        edges=[Edge(source=a, target=b, relation="depends_on") for a, b in edges],
    )


def test_dependency_change_creates_review_queue_and_preserves_original():
    original = registry()
    result = reassess_dependency_change(original, "A1")
    assert result["dependency_impact"]["all_downstream_dependents"] == [
        "lemma", "theorem"
    ]
    queue = result["tect_x"]["claim_review_queue"]
    assert [item["claim_id"] for item in queue] == ["lemma", "theorem"]
    assert all(item["proposed_state"] == "UNDER_REVIEW" for item in queue)
    assert all(item["human_review_required"] for item in queue)
    assert original.claims[0].status == "SUPPORTED"
    assert result["original_registry_preserved"] is True


def test_tga_structural_comparison_is_attached_to_reassessment():
    result = reassess_dependency_change(
        registry(),
        "A1",
        observed_system=system(["x"], []),
        target_system=system(["x", "y"], [("x", "y")]),
    )
    assert result["tga_reassessment"]["missing_nodes"] == ["y"]
    assert result["tga_reassessment"]["missing_edges"] == [
        ["x", "y", "depends_on", True]
    ]


def test_tga_requires_both_systems():
    with pytest.raises(ValueError, match="supplied together"):
        reassess_dependency_change(
            registry(), "A1", observed_system=system(["x"], [])
        )


def test_invalid_registry_rejected_before_reassessment():
    broken = registry()
    broken.dependencies.append(Dependency("missing", "theorem"))
    with pytest.raises(ValueError, match="invalid proof registry"):
        reassess_dependency_change(broken, "A1")


def test_tect_gate_blocks_supported_without_evidence_and_review():
    with pytest.raises(ValueError, match="evidence IDs"):
        govern_claim_transition(registry(), "lemma", "SUPPORTED")


def test_tect_gate_requires_reviewer_and_verification_record():
    with pytest.raises(ValueError, match="reviewer"):
        govern_claim_transition(
            registry(), "lemma", "SUPPORTED",
            evidence_ids=("e1",), verification_record_id="v1",
            rationale="reviewed",
        )
    with pytest.raises(ValueError, match="verification record"):
        govern_claim_transition(
            registry(), "lemma", "SUPPORTED",
            evidence_ids=("e1",), reviewer="reviewer",
            rationale="reviewed",
        )


def test_valid_tect_transition_records_provenance_and_preserves_other_claims():
    updated = govern_claim_transition(
        registry(), "lemma", "REPRODUCED",
        evidence_ids=("evidence-new",), reviewer="independent reviewer",
        verification_record_id="verify-001", rationale="Independent reproduction",
    )
    states = {claim.id: claim.status for claim in updated.claims}
    assert states["lemma"] == "REPRODUCED"
    assert states["theorem"] == "REPRODUCED"
    assert states["independent"] == "SUPPORTED"
    lemma = next(claim for claim in updated.claims if claim.id == "lemma")
    assert lemma.evidence_ids == ("evidence-new",)
    assert "verification:verify-001" in lemma.provenance
