from imia.remetheon_pipeline import process_report


def _report():
    claim_ref = "PNP.CLAIM.BRIDGE.1"
    return {
        "schema_version": "1.0.0",
        "provider": "offline_simulation",
        "ai_generated": False,
        "selected_tracks": ["P-versus-NP"],
        "certification": "NOT_CERTIFIED",
        "proof_promotion": "NONE",
        "source_sha256": {"targets.json": "a" * 64},
        "human_review_required": True,
        "automatic_merge_or_claim_promotion": False,
        "packets": [{
            "model_key": "P-versus-NP",
            "official_source": "https://www.claymath.org/millennium/p-vs-np/",
            "target_statement": "Determine whether every problem whose solution is efficiently verifiable is efficiently solvable.",
            "mathematical_gap": "The full general implication remains open.",
            "traceable_claim_id": claim_ref,
            "research_focus": {
                "route_id": "PNP.ROUTE.BRIDGE.1",
                "quantifiers": "For all encoded inputs and all input lengths in the target complexity model.",
            },
            "certification": "NOT_CERTIFIED",
            "proof_completed": False,
            "promoted_to_solution": False,
            "clay_prize_eligible": False,
            "formal_verification_completed": False,
            "independent_mathematical_review": False,
            "next_review_action": "Expert to determine whether a nontrivial restricted lemma is useful and non-circular.",
            "iterations": [{
                "model_statement_is_verified": False,
                "formal_proof_checked": False,
                "falsification_plan_executed": False,
                "expert_review_performed": False,
                "proposal": {
                    "lemma_statement": (
                        "OPEN RESEARCH QUESTION (not a proved lemma): "
                        + claim_ref + ": determine whether this restricted encoding lemma "
                        "can be established without assuming the target separation."
                    ),
                    "assumptions": "A finite encoding model and explicitly stated size bounds.",
                    "argument_attempt": "No proof is established; this is a task candidate only.",
                    "clay_bridge_status": "UNPROVEN: " + claim_ref + " — global implication unresolved",
                },
                "skeptic": {
                    "verdict": "REVISE",
                    "identified_gap": "No implication from the restricted model to the general complexity statement is established.",
                },
                "reviewer": {
                    "verdict": "REVISE",
                    "reason": "A domain expert must define a precise nontrivial sublemma.",
                },
            }],
        }],
    }


def test_end_to_end_report_intake_and_task_plan_preserve_status_and_provenance():
    result = process_report(_report())
    assert result["schema"] == "imia.remetheon.pipeline.v1"
    assert result["status"] == "PLANNING_ONLY"
    assert result["report_provider"] == "offline_simulation"
    assert result["ai_generated"] is False
    assert result["intake"]["intake_status"] == "UNVERIFIED_CANDIDATES_PENDING_HUMAN_REVIEW"
    task = result["formalization_plan"]["tasks"][0]
    assert task["track"] == "P-versus-NP"
    assert task["source_traceable_claim_ref"] == "PNP.CLAIM.BRIDGE.1"
    assert task["source_route_id"] == "PNP.ROUTE.BRIDGE.1"
    assert task["kernel_check_status"] == "NOT_RUN"
    assert result["execution"]["model_invoked"] is False
    assert result["execution"]["proof_registry_mutated"] is False
    assert result["execution"]["claim_promoted"] is False
    assert result["execution"]["millennium_problem_solved"] is False


def test_pipeline_fails_closed_if_report_claims_solution():
    report = _report()
    report["packets"][0]["proof_completed"] = True
    try:
        process_report(report)
    except ValueError:
        pass
    else:
        raise AssertionError("over-claimed report must be rejected")
