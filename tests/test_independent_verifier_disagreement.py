from __future__ import annotations

import copy
import hashlib

from imia.independent_verifier_disagreement import compare_independent_verifier_results


def record(verifier, implementation, verdict="ACCEPT", *, input_bytes=b"same input"):
    return {
        "verifier_id": verifier,
        "implementation_id": implementation,
        "version": "1.0.0",
        "verdict": verdict,
        "input_sha256": hashlib.sha256(input_bytes).hexdigest(),
        "result_sha256": hashlib.sha256(f"{verifier}:{verdict}".encode()).hexdigest(),
        "run_id": f"run-{verifier}",
        "commit_sha": "a" * 40,
    }


def test_fi011_disagreement_preserves_both_records_and_quarantines():
    left = record("rust-checker", "impl-rust", "ACCEPT")
    right = record("cpp-checker", "impl-cpp", "REJECT")
    before_left, before_right = copy.deepcopy(left), copy.deepcopy(right)

    report = compare_independent_verifier_results(left, right)

    assert report["classification"] == "VERIFIER_DISAGREEMENT"
    assert report["disposition"] == "QUARANTINE_ESCALATE"
    assert [item["record"] for item in report["verifier_records"]] == [left, right]
    assert [item["record_sha256"] for item in report["verifier_records"]]
    assert left == before_left and right == before_right
    assert report["majority_vote_used"] is False
    assert report["claim_correctness_established"] is False


def test_fi011_same_verdict_is_not_promoted_to_verified():
    report = compare_independent_verifier_results(
        record("rust-checker", "impl-rust", "ACCEPT"),
        record("cpp-checker", "impl-cpp", "ACCEPT"),
    )
    assert report["classification"] == "VERIFIER_AGREEMENT"
    assert report["disposition"] == "REVIEW_REQUIRED"
    assert report["claim_correctness_established"] is False


def test_fi011_different_input_digests_are_incomparable():
    report = compare_independent_verifier_results(
        record("rust-checker", "impl-rust"),
        record("cpp-checker", "impl-cpp", input_bytes=b"different input"),
    )
    assert report["classification"] == "INCOMPARABLE_INPUTS"
    assert report["disposition"] == "BLOCKED"
    assert report["verifier_records"][0]["record"] is not None
    assert report["verifier_records"][1]["record"] is not None


def test_fi011_same_implementation_is_not_independent():
    report = compare_independent_verifier_results(
        record("checker-a", "shared-engine"),
        record("checker-b", "shared-engine", "REJECT"),
    )
    assert report["classification"] == "INDEPENDENCE_NOT_ESTABLISHED"
    assert report["disposition"] == "BLOCKED"


def test_fi011_missing_or_invalid_provenance_fails_closed():
    invalid = record("checker-b", "impl-b")
    invalid["commit_sha"] = "not-a-commit"
    report = compare_independent_verifier_results(
        record("checker-a", "impl-a"), invalid,
    )
    assert report["classification"] == "INVALID_EVIDENCE_RECORD"
    assert report["disposition"] == "BLOCKED"
    assert report["verifier_records"][0]["record"] is not None
    assert report["verifier_records"][1]["record"] is not None


def test_fi011_malformed_verdict_and_non_json_record_fail_closed():
    malformed_verdict = record("checker-b", "impl-b")
    malformed_verdict["verdict"] = ["ACCEPT"]
    report = compare_independent_verifier_results(
        record("checker-a", "impl-a"), malformed_verdict,
    )
    assert report["classification"] == "INVALID_EVIDENCE_RECORD"
    assert report["disposition"] == "BLOCKED"

    non_json_extra = record("checker-c", "impl-c")
    non_json_extra["unexpected"] = object()
    report = compare_independent_verifier_results(
        record("checker-a", "impl-a"), non_json_extra,
    )
    assert report["classification"] == "INVALID_EVIDENCE_RECORD"
    assert report["disposition"] == "BLOCKED"
