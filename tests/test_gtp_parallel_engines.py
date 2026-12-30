import hashlib

import pytest

from imia.gtp_benchmark import evaluate_search_cases
from imia.gtp_counterexample import search_counterexample
from imia.gtp_independent_verifier import audit_proof_artifact
from imia.gtp_lemma_library import register_lemma, retrieve_lemmas
from imia.gtp_proof_search import bounded_proof_search


D = "a" * 64


def test_search_requires_kernel_acceptance_and_exact_binding():
    candidates = [
        {"theorem_digest": "b" * 64, "artifact": "bad"},
        {"theorem_digest": D, "artifact": "theorem x : True := by trivial"},
    ]
    result = bounded_proof_search(D, candidates, lambda c: {"status": "LEAN_ACCEPTED"})
    assert result["status"] == "FOUND"
    assert result["attempted"][0]["status"] == "THEOREM_BINDING_MISMATCH"
    assert result["claim_promoted"] is False


def test_search_distinguishes_exact_exhaustion_from_budget_limit():
    one_candidate = [{"theorem_digest": D, "artifact": "x"}]
    exact = bounded_proof_search(
        D, one_candidate, lambda c: {"status": "REJECTED"}, max_candidates=1
    )
    assert exact["status"] == "EXHAUSTED"

    over_budget = bounded_proof_search(
        D,
        [
            {"theorem_digest": D, "artifact": "x"},
            {"theorem_digest": D, "artifact": "y"},
        ],
        lambda c: {"status": "REJECTED"},
        max_candidates=1,
    )
    assert over_budget["status"] == "LIMIT_REACHED"
    assert over_budget["candidate_count"] == 1
    assert over_budget["claim_promoted"] is False


def test_search_records_verifier_and_stream_exceptions():
    def broken_verifier(_candidate):
        raise RuntimeError("backend unavailable")

    result = bounded_proof_search(
        D, [{"theorem_digest": D, "artifact": "x"}], broken_verifier
    )
    assert result["status"] == "EXHAUSTED"
    assert result["attempted"][0] == {
        "index": 0,
        "status": "VERIFIER_ERROR",
        "error_type": "RuntimeError",
    }

    def broken_stream():
        yield {"theorem_digest": D, "artifact": "x"}
        raise OSError("stream interrupted")

    stream_result = bounded_proof_search(
        D, broken_stream(), lambda _candidate: {"status": "REJECTED"}
    )
    assert stream_result["status"] == "ERROR"
    assert stream_result["stream_error_type"] == "OSError"


def test_search_rejects_malformed_candidates_and_unserializable_verifier_records():
    result = bounded_proof_search(
        D,
        [None, {"theorem_digest": D, "artifact": "x"}],
        lambda _candidate: {"status": "LEAN_ACCEPTED", "nonfinite": float("nan")},
    )
    assert result["status"] == "EXHAUSTED"
    assert result["attempted"][0]["status"] == "MALFORMED_CANDIDATE"
    assert result["attempted"][1]["status"] == "UNSERIALIZABLE_VERIFIER_RESULT"


def test_search_rejects_invalid_limits_and_digest():
    with pytest.raises(ValueError):
        bounded_proof_search("not-a-digest", [], lambda _candidate: {})
    with pytest.raises(ValueError):
        bounded_proof_search(D, [], lambda _candidate: {}, max_candidates=0)


def test_counterexample_is_finite_scoped():
    result = search_counterexample(D, [range(3)], lambda x: True, lambda x: x > 0)
    assert result["status"] == "COUNTEREXAMPLE"
    assert result["counterexample"] == [0]
    assert result["universal_proof"] is False


def test_lemma_catalogue_is_immutable_and_retrievable():
    lemma = {
        "lemma_id": "L1",
        "statement": "natural addition identity",
        "domain": "number_theory",
        "source": "textbook",
        "assumptions": "Nat",
        "formal_artifact": "lemma",
    }
    records = register_lemma([], lemma)
    assert retrieve_lemmas(
        records, domain="number_theory", query_terms=["addition"]
    )[0]["lemma_id"] == "L1"
    with pytest.raises(ValueError):
        register_lemma(records, {**lemma, "statement": "changed"})
    tampered = ({**records[0], "statement": "substituted"},)
    with pytest.raises(ValueError, match="digest mismatch"):
        retrieve_lemmas(tampered)
    with pytest.raises(ValueError, match="duplicate lemma ID"):
        register_lemma(records + records, {**lemma, "lemma_id": "L2"})


def test_artifact_audit_checks_digest_and_axioms():
    artifact = "theorem x : True := by trivial"
    record = {
        "status": "LEAN_ACCEPTED",
        "source_sha256": hashlib.sha256(artifact.encode()).hexdigest(),
        "theorem_contract_sha256": D,
        "axioms": [],
    }
    assert audit_proof_artifact(D, artifact, record)["status"] == "AUDIT_PASS"
    missing_inventory = dict(record)
    missing_inventory.pop("axioms")
    assert audit_proof_artifact(D, artifact, missing_inventory)["status"] == "AUDIT_REJECTED"
    record["axioms"] = ["Classical.choice"]
    assert audit_proof_artifact(D, artifact, record)["status"] == "AUDIT_REJECTED"


def test_benchmark_keeps_limit_distinct_from_exhaustion():
    result = evaluate_search_cases(
        [
            {"case_id": "1", "domain": "algebra", "outcome": "FOUND"},
            {"case_id": "2", "domain": "algebra", "outcome": "LIMIT_REACHED"},
        ]
    )
    assert result["outcomes"]["FOUND"] == 1
    assert result["outcomes"]["LIMIT_REACHED"] == 1
    assert result["found_rate"] == 0.5
