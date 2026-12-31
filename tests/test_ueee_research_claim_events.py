import pytest

from imia.research_event_store import ResearchEventStore
from imia.ueee_research_claim_events import (
    ResearchClaimEvidenceError,
    record_research_claim_event,
)

CTX = {
    "experiment_id": "exp-claims-1",
    "source_component": "claim-auditor",
    "source_commit": "a" * 40,
}
BASE = {
    "observation_id": "claim-observation-1",
    "observed_at": "2026-12-31T10:00:00Z",
    "source_component": "formal-verifier",
    "diagnostic": "bounded evidence observation",
    "raw_evidence_artifact_id": "artifact:raw-claim-evidence",
    "scope": "one declared finite instance",
}
CASES = [
    ("E126", {"instance_sha256": "b" * 64, "sat_witness_artifact_id": "witness-1", "solver_identity": "solver-1", "witness_verifier_identity": "witness-checker-1", "witness_verification_result": "PASS"}, "SUPPORTED_BOUNDED"),
    ("E127", {"instance_sha256": "b" * 64, "proof_certificate_artifact_id": "proof-1", "certificate_format": "DRAT", "verifier_identity": "checker-1", "certificate_verification_result": "PASS"}, "SUPPORTED_BOUNDED"),
    ("E128", {"instance_sha256": "b" * 64, "solver_status": "UNSAT", "solver_identity": "solver-1"}, "UNVERIFIED"),
    ("E129", {"benchmark_id": "bench-1", "metric_name": "runtime_ms", "baseline_value": 10.0, "observed_value": 8.0, "metric_direction": "lower_is_better", "dataset_artifact_id": "dataset-1"}, "SUPPORTED_BOUNDED"),
    ("E130", {"benchmark_id": "bench-1", "metric_name": "runtime_ms", "baseline_value": 8.0, "observed_value": 10.0, "metric_direction": "lower_is_better", "dataset_artifact_id": "dataset-1"}, "SUPPORTED_BOUNDED"),
    ("E131", {"claim_reference": "claim-1", "claimed_bound": "O(n^2)", "proof_gap": "no asymptotic argument"}, "UNPROVEN"),
    ("E132", {"claim_reference": "claim-2", "claimed_bound": "2^n", "proof_gap": "missing reduction"}, "UNPROVEN"),
    ("E133", {"claim_reference": "claim-3", "counterexample_artifact_id": "counterexample-1"}, "REJECTED"),
    ("E134", {"claim_reference": "claim-4", "independent_result_artifact_id": "independent-1", "contradiction_summary": "result differs"}, "DISPUTED"),
    ("E135", {"claim_reference": "claim-5", "assumption_description": "compactness assumed", "affected_inference": "step-4"}, "REVIEW"),
    ("E136", {"claim_reference": "claim-6", "inference_reference": "line-12", "gap_description": "unsupported implication"}, "REJECT"),
    ("E137", {"claim_reference": "claim-7", "prior_evidence_artifact_id": "prior-1", "new_evidence_artifact_id": "new-1"}, "REASSESS"),
    ("E138", {"claim_reference": "claim-8", "reproduction_artifact_id": "repro-1", "independent_reviewer": "reviewer-1", "reproduction_scope": "same finite case"}, "REPRODUCED_BOUNDED"),
    ("E139", {"claim_reference": "claim-9", "reproduction_attempt_artifact_id": "attempt-1", "failure_diagnostic": "output mismatch"}, "DISPUTED"),
    ("E140", {"claim_reference": "claim-10", "missing_evidence": "formal derivation"}, "INCONCLUSIVE"),
    ("E141", {"claim_reference": "P=NP", "proof_package_artifact_id": "candidate-proof-1", "formal_system_or_proof_format": "Lean"}, "UNDER_REVIEW"),
    ("E142", {"claim_reference": "P!=NP", "proof_package_artifact_id": "candidate-proof-2", "formal_system_or_proof_format": "Lean"}, "UNDER_REVIEW"),
    ("E143", {"claim_reference": "claim-13", "theorem_artifact_id": "theorem-1", "proved_scope": "finite-dimensional case", "excluded_scope": "general case"}, "SUPPORTED_BOUNDED"),
    ("E144", {"claim_reference": "claim-14", "claimed_scope": "all inputs", "evidence_scope": "n <= 20", "scope_gap": "unjustified extrapolation"}, "REJECT"),
]


@pytest.mark.parametrize("event_id,extra,disposition", CASES)
def test_catalogued_claim_events_preserve_declared_disposition(event_id, extra, disposition):
    result = record_research_claim_event(
        event_id=event_id, context=CTX, observation={**BASE, **extra}
    )
    assert result["event"]["disposition"] == disposition
    assert result["event"]["claim_state_transition"] == "NONE"
    assert result["event"]["scientific_truth_established"] is False
    assert result["event"]["raw_evidence_preserved_by_reference"] is True


def test_finite_sat_and_unsat_results_cannot_generalize():
    for event_id, extra, _disposition in CASES[:2]:
        result = record_research_claim_event(
            event_id=event_id, context=CTX, observation={**BASE, **extra}
        )
        assert result["event"]["details"]["conclusion_scope"] == "FINITE_INSTANCE_ONLY"
        assert result["event"]["details"]["generalization_authorized"] is False


def test_solver_status_without_certificate_is_unverified():
    result = record_research_claim_event(
        event_id="E128", context=CTX,
        observation={**BASE, **dict(CASES[2][1])}
    )
    assert result["event"]["disposition"] == "UNVERIFIED"
    assert result["event"]["details"]["certificate_present"] is False
    with pytest.raises(ResearchClaimEvidenceError, match="without a certificate"):
        record_research_claim_event(
            event_id="E128", context=CTX,
            observation={**BASE, **dict(CASES[2][1]), "proof_certificate_artifact_id": "proof"}
        )


@pytest.mark.parametrize("event_id", ["E141", "E142"])
def test_p_vs_np_proposals_never_auto_accept(event_id):
    extra = dict(next(case[1] for case in CASES if case[0] == event_id))
    result = record_research_claim_event(
        event_id=event_id, context=CTX, observation={**BASE, **extra}
    )
    assert result["event"]["disposition"] == "UNDER_REVIEW"
    assert result["event"]["details"]["claim_acceptance"] == "NOT_AUTHORIZED"
    assert result["event"]["details"]["review_gate"] == "INDEPENDENT_FORMAL_AND_HUMAN_REVIEW_REQUIRED"


def test_missing_context_creates_orphan_and_blocks_promotion():
    extra = dict(CASES[0][1])
    result = record_research_claim_event(event_id="E126", observation={**BASE, **extra})
    assert result["event"]["orphan_event"] is True
    assert result["event"]["disposition"] == "BLOCKED"
    assert result["event"]["dependent_promotion"] == "BLOCKED"


def test_bad_instance_digest_is_rejected():
    with pytest.raises(ResearchClaimEvidenceError, match="instance_sha256"):
        record_research_claim_event(
            event_id="E126", context=CTX,
            observation={**BASE, **dict(CASES[0][1]), "instance_sha256": "not-a-digest"}
        )


def test_claim_event_store_is_append_only_and_idempotent(tmp_path):
    store = ResearchEventStore(tmp_path / "claim-events.sqlite")
    args = {
        "event_id": "E133",
        "context": CTX,
        "observation": {**BASE, **dict(CASES[7][1])},
        "event_store": store,
        "session_id": "claim-governance",
    }
    first = record_research_claim_event(**args)
    second = record_research_claim_event(**args)
    assert first["persisted"] is True
    assert first["idempotent_replay"] is False
    assert second["idempotent_replay"] is True
    assert len(store.read_events("claim-governance")) == 1
