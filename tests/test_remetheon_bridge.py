from copy import deepcopy

import pytest

from imia.remetheon_bridge import SCHEMA, ingest_report


def _report():
    proposal = {
        "lemma_statement": "OPEN RESEARCH QUESTION (not a proved lemma): PNP.CLAIM.1: candidate statement",
        "assumptions": "Assume the stated finite model conditions.",
        "argument_attempt": "No proof is established.",
        "clay_bridge_status": "UNPROVEN: PNP.CLAIM.1 — global bridge remains open",
    }
    return {
        "schema_version": "1.0.0",
        "provider": "offline_simulation",
        "selected_tracks": ["P-versus-NP"],
        "certification": "NOT_CERTIFIED",
        "proof_promotion": "NONE",
        "source_sha256": {"targets": "a" * 64},
        "human_review_required": True,
        "automatic_merge_or_claim_promotion": False,
        "packets": [{
            "model_key": "P-versus-NP",
            "official_source": "https://www.claymath.org/millennium/p-vs-np/",
            "target_statement": "P versus NP target statement.",
            "mathematical_gap": "The unresolved global implication.",
            "traceable_claim_id": "PNP.CLAIM.1",
            "research_focus": {
                "route_id": "PNP.ROUTE.1",
                "quantifiers": "For all inputs of the specified size.",
            },
            "certification": "NOT_CERTIFIED",
            "proof_completed": False,
            "promoted_to_solution": False,
            "clay_prize_eligible": False,
            "formal_verification_completed": False,
            "independent_mathematical_review": False,
            "next_review_action": "Obtain independent mathematical review.",
            "iterations": [{
                "model_statement_is_verified": False,
                "formal_proof_checked": False,
                "falsification_plan_executed": False,
                "expert_review_performed": False,
                "proposal": proposal,
                "skeptic": {
                    "verdict": "REVISE",
                    "identified_gap": "The finite case does not imply the general claim.",
                },
                "reviewer": {
                    "verdict": "REVISE",
                    "reason": "No independent proof is supplied.",
                },
            }],
        }],
    }


def test_imports_candidate_as_proposed_and_preserves_provenance():
    result = ingest_report(_report())
    assert result["schema"] == SCHEMA
    assert result["intake_status"] == "UNVERIFIED_CANDIDATES_PENDING_HUMAN_REVIEW"
    assert result["proof_registry_mutated"] is False
    packet = result["packets"][0]
    assert packet["claim"]["status"] == "PROPOSED"
    assert packet["assumption"]["status"] == "ACTIVE"
    assert packet["acceptance"]["formal_check_status"] == "FORMAL_CHECK_NOT_RUN"
    assert packet["acceptance"]["millennium_problem_solved"] is False
    assert "PNP.CLAIM.1" in packet["claim"]["statement"]
    assert "REMETHEON-AI" in packet["claim"]["provenance"][0]


@pytest.mark.parametrize("path,value", [
    (("proof_promotion",), "SUPPORTED"),
    (("human_review_required",), False),
    (("automatic_merge_or_claim_promotion",), True),
    (("certification",), "CERTIFIED"),
])
def test_rejects_report_that_weakens_nonpromotion_guards(path, value):
    report = _report()
    report[path[0]] = value
    with pytest.raises(ValueError):
        ingest_report(report)


def test_rejects_packet_claim_promotion_flag():
    report = _report()
    report["packets"][0]["promoted_to_solution"] = True
    with pytest.raises(ValueError):
        ingest_report(report)


def test_rejects_verified_or_promoted_latest_iteration():
    report = _report()
    report["packets"][0]["iterations"][0]["formal_proof_checked"] = True
    with pytest.raises(ValueError):
        ingest_report(report)


def test_rejects_claim_drift_and_missing_assumptions():
    report = _report()
    report["packets"][0]["iterations"][0]["proposal"]["lemma_statement"] = "unrelated claim"
    with pytest.raises(ValueError):
        ingest_report(report)
    report = _report()
    report["packets"][0]["iterations"][0]["proposal"]["assumptions"] = ""
    with pytest.raises(ValueError):
        ingest_report(report)


def test_rejects_track_packet_mismatch():
    report = _report()
    report["packets"][0]["model_key"] = "Riemann"
    with pytest.raises(ValueError):
        ingest_report(report)
