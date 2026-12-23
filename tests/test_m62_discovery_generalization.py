import json

import pytest

from m62_discovery_generalization import (
    DiscoveryGeneralizationEngine,
    Observation,
)


def sample_rows():
    return [
        Observation("d1", "train-a", "nominal", 10.0, 10.1, "src-1"),
        Observation("d2", "train-b", "nominal", 11.0, 10.9, "src-2"),
        Observation("d3", "holdout-c", "nominal", 12.0, 12.1, "src-3"),
        Observation("d4", "holdout-c", "edge", 20.0, 24.0, "src-4"),
    ]


def test_detects_holdout_failure_and_boundary_condition(tmp_path):
    engine = DiscoveryGeneralizationEngine(tmp_path / "m62.sqlite")
    result = engine.assess(
        "hyp-1", sample_rows(), ["holdout-c"],
        absolute_error_tolerance=1.0,
    )
    assert result.status == "FAIL"
    assert len(result.boundary_conditions) == 1
    assert result.boundary_conditions[0]["condition"] == "edge"
    assert result.discrepancy_hypotheses[0]["type"] == "condition_stratified_discrepancy"


def test_pass_is_limited_to_declared_holdout_records():
    engine = DiscoveryGeneralizationEngine()
    rows = [
        Observation("a", "train", "x", 1, 1.1, "p1"),
        Observation("b", "train", "x", 2, 2.1, "p2"),
        Observation("c", "holdout", "x", 3, 3.1, "p3"),
        Observation("d", "holdout", "y", 4, 4.1, "p4"),
    ]
    result = engine.assess("h", rows, ["holdout"], absolute_error_tolerance=0.2)
    assert result.status == "PASS"
    assert any("not proof" in item for item in result.limitations)


def test_insufficient_data_is_inconclusive():
    engine = DiscoveryGeneralizationEngine()
    rows = [Observation("a", "holdout", "x", 1, 1, "p")]
    result = engine.assess("h", rows, ["holdout"], absolute_error_tolerance=0.1)
    assert result.status == "INCONCLUSIVE"


def test_requires_explicit_holdout_domain():
    engine = DiscoveryGeneralizationEngine()
    with pytest.raises(ValueError, match="holdout domain"):
        engine.assess("h", sample_rows(), [], absolute_error_tolerance=1)


def test_rejects_non_finite_values():
    engine = DiscoveryGeneralizationEngine()
    rows = [Observation("a", "holdout", "x", float("nan"), 1, "p")]
    with pytest.raises(ValueError, match="finite"):
        engine.assess("h", rows, ["holdout"], absolute_error_tolerance=1)


def test_rejects_domain_leakage_by_definition():
    engine = DiscoveryGeneralizationEngine()
    rows = sample_rows()
    # A domain cannot be both a training and holdout domain: it is held out as a whole.
    result = engine.assess("h", rows, ["holdout-c"], absolute_error_tolerance=10)
    assert result.training_count == 2
    assert result.holdout_count == 2


def test_history_preserves_observations_and_provenance(tmp_path):
    engine = DiscoveryGeneralizationEngine(tmp_path / "history.sqlite")
    engine.assess("h", sample_rows(), ["holdout-c"], absolute_error_tolerance=1)
    history = engine.history("h")
    assert len(history) == 1
    assert history[0]["observations"][0]["provenance_id"] == "src-1"
    assert json.loads(json.dumps(history[0]))["assessment"]["status"] == "FAIL"


def test_history_is_append_only_across_assessments():
    engine = DiscoveryGeneralizationEngine()
    engine.assess("h", sample_rows(), ["holdout-c"], absolute_error_tolerance=1)
    engine.assess("h", sample_rows(), ["holdout-c"], absolute_error_tolerance=2)
    assert len(engine.history("h")) == 2
