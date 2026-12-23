from copy import deepcopy

from imia.cross_campaign_adjudication import (
    REVIEW_SCHEMA, adjudicate_cross_campaign_hypothesis,
)


def hypothesis():
    return {
        "hypothesis_id": "H-SHARED-123",
        "kind": "CROSS_CAMPAIGN_STRUCTURE",
        "status": "PROPOSED",
        "basis": {
            "campaigns": ["riemann-hypothesis", "hodge-conjecture"],
            "run_ids": ["run-r", "run-h"],
            "evidence_ids": ["ev-r", "ev-h"],
            "reproduction_assurance": {
                "state": "MATCHED_OUTPUT",
                "scientific_independence_established": False,
                "runs": [
                    {"run_id": "run-r", "state": "MATCHED_OUTPUT"},
                    {"run_id": "run-h", "state": "MATCHED_OUTPUT"},
                ],
            },
        },
    }


def review():
    return {
        "schema": REVIEW_SCHEMA,
        "review_id": "review-1",
        "reviewer": "reviewer@example.org",
        "review_record_id": "record-1",
        "reviewed_at": "2026-12-23T12:00:00Z",
        "scope_equivalence": "APPROVED",
        "definitions_audited": True,
        "adversarial_review_completed": True,
        "reviewed_campaigns": ["riemann-hypothesis", "hodge-conjecture"],
        "reviewed_evidence_ids": ["ev-r", "ev-h"],
    }


def test_complete_review_and_reproduction_allows_under_review_only():
    result = adjudicate_cross_campaign_hypothesis(hypothesis(), review())
    assert result["decision"] == "READY_FOR_EXPERT_ADJUDICATION"
    assert result["proposed_status"] == "UNDER_REVIEW"
    assert result["theorem_verified"] is False
    assert result["scientific_independence_established"] is False


def test_missing_reproduction_blocks_gate():
    item = hypothesis()
    item["basis"]["reproduction_assurance"]["runs"][1]["state"] = "MISSING"
    result = adjudicate_cross_campaign_hypothesis(item, review())
    assert result["decision"] == "BLOCKED"
    assert result["proposed_status"] == "PROPOSED"


def test_scope_equivalence_must_be_explicitly_approved():
    item = review()
    item["scope_equivalence"] = "NOT_ASSESSED"
    result = adjudicate_cross_campaign_hypothesis(hypothesis(), item)
    assert result["decision"] == "BLOCKED"
    assert any("scope-equivalence" in error for error in result["errors"])


def test_review_must_cover_all_campaigns_and_evidence():
    item = review()
    item["reviewed_campaigns"] = ["riemann-hypothesis"]
    item["reviewed_evidence_ids"] = ["ev-r"]
    result = adjudicate_cross_campaign_hypothesis(hypothesis(), item)
    assert result["decision"] == "BLOCKED"
    assert any("every supporting campaign" in error for error in result["errors"])
    assert any("every linked evidence item" in error for error in result["errors"])


def test_adversarial_review_is_required():
    item = review()
    item["adversarial_review_completed"] = False
    assert adjudicate_cross_campaign_hypothesis(hypothesis(), item)["decision"] == "BLOCKED"


def test_invalid_review_schema_fails_closed():
    item = review()
    item["schema"] = "unknown"
    assert adjudicate_cross_campaign_hypothesis(hypothesis(), item)["decision"] == "BLOCKED"


def test_non_proposed_hypothesis_cannot_be_reprocessed():
    item = hypothesis()
    item["status"] = "SUPPORTED"
    result = adjudicate_cross_campaign_hypothesis(item, review())
    assert result["decision"] == "BLOCKED"
    assert result["proposed_status"] == "SUPPORTED"


def test_gate_does_not_mutate_inputs():
    item = hypothesis()
    audit = review()
    before = deepcopy((item, audit))
    adjudicate_cross_campaign_hypothesis(item, audit)
    assert (item, audit) == before


def test_malformed_campaign_and_review_lists_fail_closed():
    item = hypothesis()
    item["basis"]["campaigns"] = [{"not": "hashable"}]
    audit = review()
    audit["reviewed_campaigns"] = [{"not": "hashable"}]
    result = adjudicate_cross_campaign_hypothesis(item, audit)
    assert result["decision"] == "BLOCKED"


def test_non_json_review_metadata_fails_closed():
    audit = review()
    audit["unexpected"] = object()
    result = adjudicate_cross_campaign_hypothesis(hypothesis(), audit)
    assert result["decision"] == "BLOCKED"
    assert any("canonical JSON" in error for error in result["errors"])
