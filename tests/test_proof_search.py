import hashlib

import pytest

from imia.formal_proof_construction import build_lean_source
from imia.lean_sublemma_runner import SPEC_SCHEMA
from imia.proof_search import (
    classify_lean_feedback, generate_tactic_candidates, run_bounded_proof_search,
)


def candidate():
    return {"candidate_id": "lemma-42", "problem_id": "p-vs-np",
            "statement": "For all n, n + 0 = n",
            "proof_strategy": "search standard arithmetic tactics"}


def test_generates_deterministic_bounded_tactic_portfolio():
    first = generate_tactic_candidates(theorem_name="T.main", proposition="True")
    second = generate_tactic_candidates(theorem_name="T.main", proposition="True")
    assert first == second
    assert [row["strategy_id"] for row in first] == [
        "simp", "aesop", "omega", "norm_num", "ring", "positivity", "decide"
    ]


def test_restricts_unknown_tactic_names():
    with pytest.raises(ValueError, match="subset"):
        generate_tactic_candidates(theorem_name="T.main", proposition="True",
                                   allowed_tactics=["run_shell"])


def test_enforces_attempt_bound():
    with pytest.raises(ValueError, match="max_candidates"):
        generate_tactic_candidates(theorem_name="T.main", proposition="True",
                                   max_candidates=8)


def test_classifies_success_and_common_compiler_failures():
    assert classify_lean_feedback({"status": "LEAN_ACCEPTED"})["category"] == "PROOF_TERM_ACCEPTED"
    assert classify_lean_feedback({"status": "TIMEOUT"})["category"] == "SEARCH_TIMEOUT"
    assert classify_lean_feedback({"status": "LEAN_REJECTED", "stderr": "unknown identifier x"})["category"] == "MISSING_IDENTIFIER_OR_IMPORT"
    assert classify_lean_feedback({"status": "LEAN_REJECTED", "stderr": "type mismatch"})["category"] == "TYPE_MISMATCH"


def test_missing_review_manifests_are_not_executed():
    result = run_bounded_proof_search(candidate=candidate(), theorem_name="IMIA.lemma42",
        lean_proposition="forall n : Nat, n + 0 = n", project_dir=".",
        reviewed_specifications={})
    assert result["search_outcome"] == "REVIEW_REQUIRED"
    assert all(row["status"] == "AWAITING_REVIEW" for row in result["attempts"])
    assert result["governance"]["claim_promoted"] is False


def test_manifest_digest_mismatch_blocks_execution(tmp_path, monkeypatch):
    project = tmp_path / "lean"
    project.mkdir()
    (project / "lakefile.lean").write_text("import Lake\n")
    attempts = generate_tactic_candidates(theorem_name="IMIA.lemma42",
        proposition="forall n : Nat, n + 0 = n", allowed_tactics=["simp"])
    source = attempts[0]
    rel = "IMIA/search_" + hashlib.sha256(b"lemma-42").hexdigest()[:10] + "_simp.lean"
    spec = {"schema": SPEC_SCHEMA, "specification_id": "s1", "target_claim_id": "c1",
        "theorem_name": "IMIA.lemma42", "source_path": rel,
        "source_sha256": "0" * 64, "proposition": "forall n : Nat, n + 0 = n",
        "reviewer": "reviewer", "reviewed_at": "2026-12-22T10:00:00Z",
        "review_attestation": "Reviewed exact theorem statement and source correspondence."}
    result = run_bounded_proof_search(candidate=candidate(), theorem_name="IMIA.lemma42",
        lean_proposition=spec["proposition"], project_dir=str(project),
        reviewed_specifications={"simp": spec}, allowed_tactics=["simp"])
    assert result["attempts"][0]["status"] == "ATTEMPT_SETUP_REJECTED"
    assert not (project / rel).exists()


def test_executes_only_manifest_bound_source_and_retains_success(tmp_path, monkeypatch):
    project = tmp_path / "lean"
    project.mkdir()
    (project / "lakefile.lean").write_text("import Lake\n")
    theorem = "IMIA.lemma42"
    proposition = "forall n : Nat, n + 0 = n"
    attempt = generate_tactic_candidates(theorem_name=theorem, proposition=proposition,
                                         allowed_tactics=["simp"])[0]
    rel = "IMIA/search_" + hashlib.sha256(b"lemma-42").hexdigest()[:10] + "_simp.lean"
    spec = {"schema": SPEC_SCHEMA, "specification_id": "s1", "target_claim_id": "c1",
        "theorem_name": theorem, "source_path": rel, "source_sha256": attempt["source_sha256"],
        "proposition": proposition, "reviewer": "reviewer",
        "reviewed_at": "2026-12-22T10:00:00Z",
        "review_attestation": "Reviewed exact theorem statement and source correspondence."}
    def fake(**kwargs):
        assert kwargs["proof_term"] == "by simp"
        return {"execution": {"status": "LEAN_ACCEPTED"},
                "evidence_sha256": "a" * 64}
    monkeypatch.setattr("imia.proof_search.construct_and_verify_candidate", fake)
    result = run_bounded_proof_search(candidate=candidate(), theorem_name=theorem,
        lean_proposition=proposition, project_dir=str(project),
        reviewed_specifications={"simp": spec}, allowed_tactics=["simp"])
    assert result["search_outcome"] == "CANDIDATE_ACCEPTED_BY_LEAN"
    assert result["selected_attempt"] == "simp"
    assert result["governance"]["millennium_problem_solved"] is False


def test_failed_attempts_are_classified_and_not_promoted(tmp_path, monkeypatch):
    project = tmp_path / "lean"
    project.mkdir()
    (project / "lakefile.lean").write_text("import Lake\n")
    theorem = "IMIA.lemma42"
    proposition = "True"
    attempt = generate_tactic_candidates(theorem_name=theorem, proposition=proposition,
                                         allowed_tactics=["aesop"])[0]
    rel = "IMIA/search_" + hashlib.sha256(b"lemma-42").hexdigest()[:10] + "_aesop.lean"
    spec = {"schema": SPEC_SCHEMA, "specification_id": "s1", "target_claim_id": "c1",
        "theorem_name": theorem, "source_path": rel, "source_sha256": attempt["source_sha256"],
        "proposition": proposition, "reviewer": "reviewer",
        "reviewed_at": "2026-12-22T10:00:00Z",
        "review_attestation": "Reviewed exact theorem statement and source correspondence."}
    def fake(**kwargs):
        return {"execution": {"status": "LEAN_REJECTED", "stderr": "unsolved goals"},
                "evidence_sha256": "b" * 64}
    monkeypatch.setattr("imia.proof_search.construct_and_verify_candidate", fake)
    result = run_bounded_proof_search(candidate=candidate(), theorem_name=theorem,
        lean_proposition=proposition, project_dir=str(project),
        reviewed_specifications={"aesop": spec}, allowed_tactics=["aesop"])
    assert result["attempts"][0]["classification"]["category"] == "GOAL_STATE_MISMATCH"
    assert result["governance"]["claim_promoted"] is False


def test_manifest_required_per_strategy():
    attempts = generate_tactic_candidates(theorem_name="T.main", proposition="True",
                                          allowed_tactics=["simp", "omega"])
    assert len(attempts) == 2
    assert attempts[0]["source_sha256"] != attempts[1]["source_sha256"]


def test_source_generation_matches_milestone_41_builder():
    generated = generate_tactic_candidates(theorem_name="T.main", proposition="True",
                                            allowed_tactics=["simp"])[0]
    assert generated["source"] == build_lean_source(theorem_name="T.main",
        proposition="True", proof_term="by simp")
