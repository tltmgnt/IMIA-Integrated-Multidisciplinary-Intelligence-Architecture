from imia.independent_discovery_network import (
    SCHEMA, assess_discovery_network, canonical_digest, validate_network_evidence,
)


def _claim():
    return {
        "claim_id": "claim-001",
        "statement": "Frozen bounded proposition P for inputs in domain D.",
        "source_sha256": "a" * 64,
        "origin": {
            "origin_actor_id": "author-1",
            "origin_organization_id": "lab-a",
            "origin_implementation_id": "impl-a",
            "origin_environment_id": "env-a",
        },
    }


def _evidence(lane, evidence_id, outcome):
    item = {
        "schema": SCHEMA, "evidence_id": evidence_id, "claim_id": "claim-001",
        "lane": lane, "actor_id": f"reviewer-{evidence_id}",
        "organization_id": f"org-{evidence_id}", "implementation_id": f"impl-{evidence_id}",
        "environment_id": f"env-{evidence_id}", "method_id": f"method-{evidence_id}",
        "scope": "Frozen bounded domain D.", "source_sha256": "a" * 64,
        "artifact_sha256": ("c" if evidence_id == "e1" else "d") * 64,
        "outcome": outcome, "executed_at": "2026-12-30T12:00:00Z",
        "conflict_reviewed": True, "conflict_found": False,
    }
    if lane == "external_reproduction":
        item.update({
            "execution_control": "REPRODUCER_CONTROLLED",
            "candidate_artifact_received_before_execution": True,
            "method_difference": "independent method", "method_id": "primary method",
        })
    if lane == "formal_proof_review":
        item.update({"statement_fidelity_reviewed": True, "assumptions_reviewed": True,
                     "proof_artifact_sha256": "e" * 64})
    if lane == "scientific_falsification":
        item["falsification_scope"] = "All cases in finite domain D."
    return item


def _complete_evidence():
    return [
        _evidence("independent_implementation", "e1", "MATCH"),
        _evidence("external_reproduction", "e2", "REPRODUCED"),
        _evidence("formal_proof_review", "e3", "ACCEPTED"),
        _evidence("scientific_falsification", "e4", "NO_COUNTEREXAMPLE_WITHIN_SCOPE"),
    ]


def test_missing_lanes_block_claim_acceptance():
    result = assess_discovery_network(
        _claim(), _complete_evidence()[:1],
        required_lanes=["independent_implementation", "external_reproduction"],
    )
    assert result["status"] == "BLOCKED"
    assert result["claim_accepted"] is False


def test_complete_network_is_only_eligible_until_human_acceptance():
    result = assess_discovery_network(
        _claim(), _complete_evidence(),
        required_lanes=["independent_implementation", "external_reproduction",
                        "formal_proof_review", "scientific_falsification"],
    )
    assert result["status"] == "ELIGIBLE_FOR_HUMAN_ACCEPTANCE"
    assert result["claim_accepted"] is False
    assert len(result["evidence_bundle_sha256"]) == 64


def test_human_acceptance_must_bind_exact_bundle_and_authority():
    evidence = _complete_evidence()
    required = ["independent_implementation", "external_reproduction",
                "formal_proof_review", "scientific_falsification"]
    pending = assess_discovery_network(_claim(), evidence, required_lanes=required)
    approval = {
        "decision": "ACCEPT", "reviewer_id": "independent-chair",
        "evidence_bundle_sha256": pending["evidence_bundle_sha256"],
        "authorization_basis": "HUMAN_AUTHORIZED_REVIEW",
    }
    result = assess_discovery_network(
        _claim(), evidence, required_lanes=required, human_acceptance=approval
    )
    assert result["status"] == "ACCEPTED"
    assert result["claim_accepted"] is True


def test_stale_human_acceptance_cannot_accept_changed_evidence():
    evidence = _complete_evidence()
    required = ["independent_implementation", "external_reproduction"]
    pending = assess_discovery_network(_claim(), evidence, required_lanes=required)
    approval = {
        "decision": "ACCEPT", "reviewer_id": "chair",
        "evidence_bundle_sha256": "0" * 64,
        "authorization_basis": "HUMAN_AUTHORIZED_REVIEW",
    }
    result = assess_discovery_network(
        _claim(), evidence, required_lanes=required, human_acceptance=approval
    )
    assert result["status"] == "BLOCKED"
    assert result["claim_accepted"] is False


def test_counterexample_rejects_claim_even_if_other_lanes_pass():
    evidence = _complete_evidence()
    evidence[-1]["outcome"] = "COUNTEREXAMPLE_FOUND"
    result = assess_discovery_network(
        _claim(), evidence,
        required_lanes=["independent_implementation", "external_reproduction",
                        "formal_proof_review", "scientific_falsification"],
    )
    assert result["status"] == "REJECTED"


def test_origin_reuse_is_not_independent():
    evidence = _complete_evidence()
    evidence[0]["organization_id"] = "lab-a"
    result = validate_network_evidence(evidence[0], claim=_claim())
    assert result["valid"] is False
    assert any("not independent" in error for error in result["errors"])


def test_external_reproduction_requires_control_and_method_separation():
    item = _evidence("external_reproduction", "e2", "REPRODUCED")
    item["execution_control"] = "CANDIDATE_CONTROLLED"
    item["method_difference"] = item["method_id"]
    result = validate_network_evidence(item, claim=_claim())
    assert result["valid"] is False


def test_evidence_bound_to_different_claim_source_is_rejected():
    item = _evidence("independent_implementation", "e1", "MATCH")
    item["source_sha256"] = "f" * 64
    result = validate_network_evidence(item, claim=_claim())
    assert result["valid"] is False
    assert any("frozen claim source" in error for error in result["errors"])


def test_non_mapping_evidence_is_blocked_without_exception():
    result = assess_discovery_network(
        _claim(), ["not-an-object"],
        required_lanes=["independent_implementation"],
    )
    assert result["status"] == "BLOCKED"
    assert result["claim_accepted"] is False


def test_inconclusive_reproduction_cannot_satisfy_required_lane():
    evidence = _complete_evidence()
    evidence[1]["outcome"] = "INCONCLUSIVE"
    result = assess_discovery_network(
        _claim(), evidence,
        required_lanes=["independent_implementation", "external_reproduction"],
    )
    assert result["status"] == "BLOCKED"
    assert result["claim_accepted"] is False
