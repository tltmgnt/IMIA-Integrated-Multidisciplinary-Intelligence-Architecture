import copy

import pytest

from imia.independent_mathematical_review import (
    assess_independent_mathematical_review,
    verify_independent_review_fingerprint,
)

CLAIM, STATEMENT, COMMIT = "quiver.moment-map.example", "a" * 64, "abc123def456"


def packet(**overrides):
    value = {
        "schema": "imia.independent-mathematical-review.v1",
        "claim_id": CLAIM, "statement_sha256": STATEMENT, "source_commit": COMMIT,
        "reviewer": {"identity": "Dr Reviewer", "expertise": "algebraic geometry",
                     "affiliation": "Independent Institute"},
        "independence": {"not_author": True, "not_implementer": True,
                         "conflict_of_interest": "none"},
        "review_method": "line-by-line derivation and independent calculation",
        "review_scope": "finite rational moment-map identities only",
        "review_date": "2026-12-24",
        "checklist": [
            {"id": "statement", "status": "PASSED", "finding": "Exact statement checked."},
            {"id": "hypotheses", "status": "PASSED", "finding": "Hypotheses enumerated."},
            {"id": "boundary", "status": "PASSED", "finding": "Boundary cases checked."},
            {"id": "dimensions", "status": "PASSED", "finding": "Domains checked."},
            {"id": "scope", "status": "PASSED", "finding": "Scope respected."},
        ],
        "assumptions_reviewed": ["All matrices have declared rational entries."],
        "independent_check": {"status": "PASSED", "method": "separate exact arithmetic",
            "separate_codebase": True, "separate_runtime": True, "artifact_sha256": "b" * 64},
        "counterexample_analysis": {"method": "exact adversarial search",
            "scope": "declared finite fixture domain",
            "status": "NO_COUNTEREXAMPLE_FOUND_WITHIN_SCOPE", "artifact_sha256": "c" * 64},
        "objections": [], "evidence": ["review-report://review-001"],
        "decision": "ACCEPTED",
        "rationale": "Supported within the declared assumptions and scope.",
    }
    value.update(overrides)
    return value


def assess(value=None, **expected):
    return assess_independent_mathematical_review(value or packet(),
        expected_claim_id=expected.get("claim_id", CLAIM),
        expected_statement_sha256=expected.get("statement", STATEMENT),
        expected_source_commit=expected.get("commit", COMMIT),
        author=expected.get("author", "IMIA Author"))


def test_scoped_acceptance_never_claims_truth():
    result = assess()
    assert result["status"] == "REVIEW_ACCEPTED_WITHIN_DECLARED_SCOPE"
    assert result["limits"]["mathematical_truth_established"] is False
    assert result["limits"]["reviewer_identity_authenticated"] is False
    assert verify_independent_review_fingerprint(result)


@pytest.mark.parametrize(("expected", "blocker"), [
    ({"claim_id": "other"}, "CLAIM_ID_MISMATCH"),
    ({"statement": "d" * 64}, "STATEMENT_MISMATCH"),
    ({"commit": "other"}, "SOURCE_COMMIT_MISMATCH"),
])
def test_claim_binding_mismatch_blocks(expected, blocker):
    assert blocker in assess(**expected)["blockers"]


def test_reviewer_cannot_be_author():
    assert "REVIEWER_IS_AUTHOR" in assess(author="Dr Reviewer")["blockers"]


def test_implementer_must_be_independent():
    value = packet()
    value["independence"]["not_implementer"] = False
    assert "IMPLEMENTER_INDEPENDENCE_NOT_DECLARED" in assess(value)["blockers"]


def test_conflict_must_be_assessed():
    value = packet()
    value["independence"]["conflict_of_interest"] = "unknown"
    assert "CONFLICT_OF_INTEREST_NOT_ASSESSED" in assess(value)["blockers"]


def test_failed_review_check_blocks():
    value = packet()
    value["checklist"][2]["status"] = "FAILED"
    assert "REVIEW_CHECK_FAILED:boundary" in assess(value)["blockers"]


def test_not_applicable_requires_rationale():
    value = packet()
    value["checklist"][0] = {"id": "statement", "status": "NOT_APPLICABLE",
                             "finding": "Not applicable."}
    with pytest.raises(ValueError, match="rationale"):
        assess(value)


def test_shared_codebase_is_not_independent():
    value = packet()
    value["independent_check"]["separate_codebase"] = False
    assert "INDEPENDENT_CODEBASE_NOT_ESTABLISHED" in assess(value)["blockers"]


def test_counterexample_blocks_acceptance():
    value = packet()
    value["counterexample_analysis"]["status"] = "COUNTEREXAMPLE_FOUND"
    assert "COUNTEREXAMPLE_FOUND" in assess(value)["blockers"]


def test_acceptance_with_objections_blocks():
    value = packet()
    value["objections"] = ["Unresolved boundary case."]
    assert "ACCEPTANCE_HAS_UNRESOLVED_OBJECTIONS" in assess(value)["blockers"]


def test_non_acceptance_requires_objections():
    value = packet(decision="FURTHER_TESTING")
    assert "NON_ACCEPTANCE_REQUIRES_OBJECTIONS" in assess(value)["blockers"]


def test_disclosed_conflict_is_retained_for_governance():
    value = packet()
    value["independence"]["conflict_of_interest"] = "disclosed"
    value["independence"]["conflict_disclosure"] = "Prior consulting relationship."
    assert assess(value)["status"] == "REVIEW_ACCEPTED_WITHIN_DECLARED_SCOPE"


def test_fingerprint_detects_tampering():
    result = assess()
    changed = copy.deepcopy(result)
    changed["review_scope"] = "unbounded theorem"
    assert not verify_independent_review_fingerprint(changed)
