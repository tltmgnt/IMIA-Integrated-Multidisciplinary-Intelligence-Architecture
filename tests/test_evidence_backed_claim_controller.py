from copy import deepcopy

from imia.campaign_adjudication_audit import AdjudicationLedger
from imia.evidence_backed_claim_controller import (
    assess_evidence_currentness, record_adjudication,
)
from imia.proof_registry import Claim, ProofRegistry
from imia.cross_campaign_adjudication import REVIEW_SCHEMA


def sample():
    hypothesis = {
        "hypothesis_id": "H-1", "kind": "CROSS_CAMPAIGN_STRUCTURE",
        "status": "PROPOSED",
        "basis": {
            "campaigns": ["riemann-hypothesis", "hodge-conjecture"],
            "run_ids": ["r1", "r2"], "evidence_ids": ["e1", "e2"],
            "reproduction_assurance": {
                "state": "MATCHED_OUTPUT",
                "scientific_independence_established": False,
                "runs": [{"run_id": "r1", "state": "MATCHED_OUTPUT"},
                         {"run_id": "r2", "state": "MATCHED_OUTPUT"}],
            },
        },
    }
    review = {
        "schema": REVIEW_SCHEMA, "review_id": "rv1", "reviewer": "expert-1",
        "review_record_id": "rec1", "reviewed_at": "2026-12-23T12:00:00Z",
        "scope_equivalence": "APPROVED", "definitions_audited": True,
        "adversarial_review_completed": True,
        "reviewed_campaigns": ["riemann-hypothesis", "hodge-conjecture"],
        "reviewed_evidence_ids": ["e1", "e2"],
    }
    registry = ProofRegistry(claims=[
        Claim("H-1", "A proposed cross-campaign structure.", "PROPOSED",
              ("e1", "e2"), ("campaign-review",))
    ])
    return registry, hypothesis, review, AdjudicationLedger()


def test_valid_gate_records_only_under_review():
    registry, hypothesis, review, ledger = sample()
    result = record_adjudication(registry, hypothesis, review, ledger)
    assert result["decision"] == "RECORDED"
    assert result["registry"].claims[0].status == "UNDER_REVIEW"
    assert registry.claims[0].status == "PROPOSED"
    assert result["reviewer_identity_authenticated"] is False
    assert result["theorem_verified"] is False
    assert ledger.verify().valid


def test_invalid_gate_does_not_append_or_change_registry():
    registry, hypothesis, review, ledger = sample()
    review["scope_equivalence"] = "UNKNOWN"
    result = record_adjudication(registry, hypothesis, review, ledger)
    assert result["decision"] == "BLOCKED"
    assert ledger.events == ()
    assert registry.claims[0].status == "PROPOSED"


def test_unlinked_evidence_blocks_transition():
    registry, hypothesis, review, ledger = sample()
    hypothesis["basis"]["evidence_ids"] = ["unlinked"]
    result = record_adjudication(registry, hypothesis, review, ledger)
    assert result["decision"] == "BLOCKED"
    assert ledger.events == ()


def test_unauthorized_promotion_is_not_an_available_controller_action():
    registry, hypothesis, review, ledger = sample()
    result = record_adjudication(registry, hypothesis, review, ledger)
    assert result["proposed_status"] == "UNDER_REVIEW"
    assert result["registry"].claims[0].status != "SUPPORTED"
    assert result["registry"].claims[0].status != "REPRODUCED"


def test_evidence_change_marks_prior_review_stale():
    registry, hypothesis, review, ledger = sample()
    record_adjudication(registry, hypothesis, review, ledger)
    assert assess_evidence_currentness(ledger, "H-1", ["e1", "e2"])["state"] == "CURRENT"
    stale = assess_evidence_currentness(ledger, "H-1", ["e1", "e2", "e3"])
    assert stale["state"] == "STALE"
    assert stale["re_adjudication_required"] is True
    assert stale["claim_falsity_inferred"] is False


def test_missing_review_does_not_authenticate_reviewer_or_append():
    registry, hypothesis, _, ledger = sample()
    result = record_adjudication(registry, hypothesis, None, ledger)
    assert result["decision"] == "BLOCKED"
    assert ledger.events == ()


def test_ledger_tampering_is_detected():
    _, _, _, ledger = sample()
    ledger.append_adjudication("H-1", "reviewer", "a" * 64, ["e1"], "b" * 64)
    raw = ledger.to_dict()
    raw["events"][0]["reviewer"] = "substituted"
    restored = AdjudicationLedger.from_dict_unchecked(raw)
    assert not restored.verify().valid


def test_non_proposed_registry_claim_cannot_be_reprocessed():
    registry, hypothesis, review, ledger = sample()
    registry.claims[0] = Claim("H-1", "A proposed cross-campaign structure.",
                               "SUPPORTED", ("e1", "e2"))
    result = record_adjudication(registry, hypothesis, review, ledger)
    assert result["decision"] == "BLOCKED"
    assert ledger.events == ()
