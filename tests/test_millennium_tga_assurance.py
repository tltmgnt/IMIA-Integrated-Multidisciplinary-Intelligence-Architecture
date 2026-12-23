import hashlib

import pytest

from imia.millennium_tga_assurance import (
    COMMON_OBLIGATIONS,
    MillenniumTGAError,
    analyze_tga,
    build_obligation_graph,
    classify_evidence,
    evaluate_resolution_gate,
    list_millennium_tracks,
)

D = hashlib.sha256(b"test artifact").hexdigest()


def proof_record(**overrides):
    record = {
        "kind": "FORMAL_PROOF", "evidence_id": "proof-1", "artifact_sha256": D,
        "official_statement_sha256": D, "formal_statement_sha256": D,
        "proof_artifact_sha256": D, "checker_name": "Lean", "checker_version": "pinned",
        "trusted_checker_passed": True, "unapproved_axioms": [],
        "dependency_closure": True,
    }
    record.update(overrides)
    return record


def counterexample_record(**overrides):
    record = {
        "kind": "COUNTEREXAMPLE", "evidence_id": "counterexample-1", "artifact_sha256": D,
        "official_statement_sha256": D, "counterexample_sha256": D,
        "verification_proof_sha256": D, "official_hypotheses_satisfied": True,
        "violates_target": True, "trusted_checker_passed": True,
        "independent_review_count": 2,
    }
    record.update(overrides)
    return record


def test_registry_contains_six_research_tracks_and_poincare_benchmark():
    tracks = list_millennium_tracks()
    assert len(tracks) == 7
    assert sum(x.get("track_type") == "ACTIVE_RESEARCH_TRACK" for x in tracks) == 6
    assert tracks[-1]["id"] == "poincare-conjecture"
    assert tracks[-1]["official_disposition"] == "SOLVED_HISTORICALLY"


def test_graph_contains_core_and_common_proof_obligations():
    graph = build_obligation_graph("riemann-hypothesis")
    assert len(graph["nodes"]) > len(COMMON_OBLIGATIONS)
    assert graph["completeness"] == "NOT_CERTIFIED"
    assert graph["statement_status"] == "RESEARCH_PARAPHRASE_NOT_VERBATIM_TRANSCRIPTION"
    assert all(node["state"] == "OPEN" for node in graph["nodes"])


def test_poincare_is_benchmark_not_new_solution_claim():
    result = analyze_tga("poincare-conjecture")
    assert result["tga_status"] == "RECONSTRUCTION_BENCHMARK"
    assert result["solution_claim"] is False


def test_bounded_computation_never_counts_as_proof_or_refutation():
    result = classify_evidence({
        "kind": "FINITE_SEARCH", "evidence_id": "sat-small", "artifact_sha256": D,
    })
    assert result["classification"] == "COMPUTATIONAL_SUPPORT_ONLY"
    assert result["theorem_proof"] is False
    assert result["theorem_refutation"] is False


def test_formal_proof_requires_exact_statement_digest_binding():
    result = classify_evidence(proof_record(formal_statement_sha256=hashlib.sha256(b"other").hexdigest()))
    assert result["classification"] == "REJECTED_STATEMENT_BINDING_MISMATCH"


def test_checker_pass_does_not_auto_accept_proof():
    result = classify_evidence(proof_record())
    assert result["classification"] == "PROOF_CANDIDATE_PENDING_INDEPENDENT_REVIEW"
    assert result["theorem_proof"] is False


def test_unapproved_axioms_block_proof_candidate():
    result = classify_evidence(proof_record(unapproved_axioms=["sorry"]))
    assert result["classification"] == "REVIEW_REQUIRED_AXIOM_DEPENDENCIES"


def test_counterexample_requires_official_hypotheses_and_target_violation():
    result = classify_evidence(counterexample_record(official_hypotheses_satisfied=False))
    assert result["classification"] == "REJECTED_HYPOTHESES_NOT_ESTABLISHED"


def test_counterexample_requires_two_independent_reviews():
    result = classify_evidence(counterexample_record(independent_review_count=1))
    assert result["classification"] == "COUNTEREXAMPLE_CANDIDATE_PENDING_INDEPENDENT_REVIEW"


def test_resolution_gate_fails_closed_for_bounded_results():
    bounded = {"kind": "BOUNDED_COMPUTATION", "evidence_id": "probe", "artifact_sha256": D}
    result = evaluate_resolution_gate(
        "p-vs-np", evidence=[bounded], statement_ingested=True,
        semantic_alignment_reviewed=True, dependencies_closed=True,
        independent_reviews=5, community_acceptance_recorded=True,
    )
    assert result["gate_passed"] is False
    assert result["status"] == "BLOCKED_GAP_OPEN"


def test_resolution_gate_never_declares_official_solution():
    result = evaluate_resolution_gate(
        "hodge-conjecture", evidence=[proof_record()], statement_ingested=True,
        semantic_alignment_reviewed=True, dependencies_closed=True,
        independent_reviews=2, community_acceptance_recorded=True,
    )
    assert result["gate_passed"] is True
    assert result["official_resolution_declared"] is False
    assert result["status"] == "RESOLUTION_CANDIDATE_REQUIRES_AUTHORITY_REVIEW"


def test_unknown_problem_and_evidence_kind_are_rejected():
    with pytest.raises(KeyError):
        build_obligation_graph("not-a-millennium-problem")
    with pytest.raises(MillenniumTGAError):
        classify_evidence({"kind": "MAGIC", "evidence_id": "x", "artifact_sha256": D})
