import pytest

from imia.adaptive_policy_gate import (
    PolicyBenchmarkObservation,
    evaluate_policy_change,
)


def benchmark(n=24, candidate_delta=0.04):
    rows = []
    for i in range(n):
        partition = "TRAIN" if i < n // 2 else "HOLDOUT"
        rows.append(PolicyBenchmarkObservation(f"case-{i}", "baseline", partition, 0.30))
        rows.append(PolicyBenchmarkObservation(
            f"case-{i}", "candidate", partition, 0.30 - candidate_delta
        ))
    return rows


def test_paired_holdout_improvement_passes_to_review_only():
    result = evaluate_policy_change(
        benchmark(), baseline_policy_id="baseline", candidate_policy_id="candidate",
        minimum_train_cases=10, minimum_holdout_cases=10, minimum_improvement=0.02,
    )
    assert result["gate_status"] == "ELIGIBLE_FOR_INDEPENDENT_REVIEW"
    assert result["holdout_paired_cases"] == 12
    assert result["holdout_brier_improvement"] == pytest.approx(0.04)
    assert result["policy_activated"] is False
    assert result["policy_updated"] is False


def test_insufficient_holdout_evidence_blocks_policy_change():
    result = evaluate_policy_change(
        benchmark(n=12), baseline_policy_id="baseline", candidate_policy_id="candidate",
        minimum_train_cases=5, minimum_holdout_cases=10,
    )
    assert result["gate_status"] == "BLOCKED"
    assert "INSUFFICIENT_HOLDOUT_CASES" in result["blocking_reasons"]


def test_no_holdout_improvement_blocks_policy_change():
    result = evaluate_policy_change(
        benchmark(candidate_delta=-0.02), baseline_policy_id="baseline",
        candidate_policy_id="candidate", minimum_train_cases=5,
        minimum_holdout_cases=5, minimum_improvement=0.01,
    )
    assert result["gate_status"] == "BLOCKED"
    assert "HOLDOUT_IMPROVEMENT_BELOW_THRESHOLD" in result["blocking_reasons"]


def test_unpaired_holdout_cases_block_comparison():
    rows = benchmark()
    rows = [x for x in rows if not (
        x.policy_id == "candidate" and x.case_id == "case-23"
    )]
    result = evaluate_policy_change(
        rows, baseline_policy_id="baseline", candidate_policy_id="candidate",
        minimum_train_cases=5, minimum_holdout_cases=5,
    )
    assert result["gate_status"] == "BLOCKED"
    assert "HOLDOUT_CASES_NOT_PAIRED" in result["blocking_reasons"]


def test_duplicate_observations_and_invalid_scores_rejected():
    rows = benchmark()
    with pytest.raises(ValueError, match="duplicate"):
        evaluate_policy_change(
            rows + [rows[0]], baseline_policy_id="baseline",
            candidate_policy_id="candidate",
        )
    bad = PolicyBenchmarkObservation("bad", "baseline", "HOLDOUT", 2.1)
    with pytest.raises(ValueError, match="brier_score"):
        evaluate_policy_change(
            [bad], baseline_policy_id="baseline", candidate_policy_id="candidate"
        )


def test_policy_ids_and_gate_parameters_validated():
    with pytest.raises(ValueError, match="must differ"):
        evaluate_policy_change([], baseline_policy_id="same", candidate_policy_id="same")
    with pytest.raises(ValueError, match="minimum_holdout_cases"):
        evaluate_policy_change(
            [], baseline_policy_id="a", candidate_policy_id="b",
            minimum_holdout_cases=0,
        )


def test_only_declared_policies_allowed():
    rows = benchmark() + [
        PolicyBenchmarkObservation("extra", "other", "TRAIN", 0.2)
    ]
    with pytest.raises(ValueError, match="unrelated"):
        evaluate_policy_change(
            rows, baseline_policy_id="baseline", candidate_policy_id="candidate"
        )



def test_train_holdout_case_overlap_blocks_review():
    rows = benchmark()
    rows.extend([
        PolicyBenchmarkObservation("case-0", "baseline", "HOLDOUT", 0.30),
        PolicyBenchmarkObservation("case-0", "candidate", "HOLDOUT", 0.26),
    ])
    result = evaluate_policy_change(
        rows, baseline_policy_id="baseline", candidate_policy_id="candidate",
        minimum_train_cases=5, minimum_holdout_cases=5,
    )
    assert result["gate_status"] == "BLOCKED"
    assert "TRAIN_HOLDOUT_CASE_OVERLAP" in result["blocking_reasons"]
    assert result["train_holdout_overlap_case_count"] == 1


def test_non_observation_input_is_rejected_as_validation_error():
    with pytest.raises(ValueError, match="PolicyBenchmarkObservation"):
        evaluate_policy_change(
            [{"case_id": "x"}],
            baseline_policy_id="baseline",
            candidate_policy_id="candidate",
        )


def test_train_and_holdout_metrics_are_reported_separately():
    result = evaluate_policy_change(
        benchmark(), baseline_policy_id="baseline", candidate_policy_id="candidate",
        minimum_train_cases=10, minimum_holdout_cases=10,
    )
    assert result["train_brier_improvement"] == pytest.approx(0.04)
    assert result["holdout_brier_improvement"] == pytest.approx(0.04)
