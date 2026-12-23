import pytest

from m64_hypothesis_evolution import (
    Evidence,
    Hypothesis,
    HypothesisEvolutionEngine,
)


def candidates():
    return [
        Hypothesis("h-a", "Model A", {"e1": 10.0, "e2": 11.0, "e3": 20.0}, None, ("ha-src",)),
        Hypothesis("h-b", "Model B", {"e1": 10.1, "e2": 10.9, "e3": 24.0}, "h-a", ("hb-src",)),
    ]


def evidence():
    return [
        Evidence("e1", 10.0, "obs-1"),
        Evidence("e2", 11.0, "obs-2"),
    ]


def test_compares_candidates_and_ranks_by_error():
    result = HypothesisEvolutionEngine().compare(
        "ev-1", candidates(), evidence(), error_tolerance=0.2
    )
    assert result.ranking == ("h-a", "h-b")
    statuses = {x["hypothesis_id"]: x["status"] for x in result.assessments}
    assert statuses["h-a"] == "CONSISTENT_WITH_EVIDENCE"


def test_identifies_experiment_with_candidate_disagreement():
    result = HypothesisEvolutionEngine().compare(
        "ev-2", candidates(), evidence(), error_tolerance=0.2
    )
    assert result.discriminating_experiments[0]["experiment_id"] == "e3"
    assert result.discriminating_experiments[0]["prediction_spread"] == 4.0


def test_preserves_underdetermined_candidate():
    hs = [
        Hypothesis("h1", "candidate one", {"e1": 1.0}),
        Hypothesis("h2", "candidate two", {"other": 2.0}),
    ]
    result = HypothesisEvolutionEngine().compare(
        "ev-3", hs, evidence(), error_tolerance=0.1, minimum_evidence=2
    )
    status = {x["hypothesis_id"]: x["status"] for x in result.assessments}
    assert status["h2"] == "UNDERDETERMINED"


def test_marks_inconsistent_candidate_as_contradicted():
    hs = [
        Hypothesis("h1", "fits", {"e1": 10.0, "e2": 11.0}),
        Hypothesis("h2", "does not fit", {"e1": 100.0, "e2": 100.0}),
    ]
    result = HypothesisEvolutionEngine().compare(
        "ev-4", hs, evidence(), error_tolerance=1
    )
    status = {x["hypothesis_id"]: x["status"] for x in result.assessments}
    assert status["h2"] == "CONTRADICTED_BY_EVIDENCE"


def test_records_ties():
    hs = [
        Hypothesis("h1", "first", {"e1": 9.0, "e2": 12.0}),
        Hypothesis("h2", "second", {"e1": 11.0, "e2": 10.0}),
    ]
    result = HypothesisEvolutionEngine().compare(
        "ev-5", hs, evidence(), error_tolerance=2
    )
    assert ("h1", "h2") in result.unresolved_ties


def test_persists_history_and_lineage(tmp_path):
    engine = HypothesisEvolutionEngine(tmp_path / "m64.sqlite")
    engine.compare("ev-6", candidates(), evidence(), error_tolerance=1)
    assert len(engine.history()) == 1
    lineage = engine.lineage("h-a")
    assert len(lineage) == 2
    assert lineage[1]["parent_hypothesis_id"] == "h-a"


def test_rejects_duplicate_hypothesis_ids():
    hs = [candidates()[0], candidates()[0]]
    with pytest.raises(ValueError, match="unique"):
        HypothesisEvolutionEngine().compare("ev-7", hs, evidence(), error_tolerance=1)


def test_rejects_non_finite_prediction():
    hs = [
        Hypothesis("h1", "one", {"e1": float("nan")}),
        Hypothesis("h2", "two", {"e1": 1.0}),
    ]
    with pytest.raises(ValueError, match="valid"):
        HypothesisEvolutionEngine().compare("ev-8", hs, evidence(), error_tolerance=1)


def test_rejects_non_finite_evidence():
    hs = [
        Hypothesis("h1", "one", {"e1": 1.0}),
        Hypothesis("h2", "two", {"e1": 2.0}),
    ]
    with pytest.raises(ValueError, match="finite"):
        HypothesisEvolutionEngine().compare(
            "ev-9", hs, [Evidence("e1", float("inf"), "p")], error_tolerance=1
        )


def test_keeps_negative_evidence_and_provenance(tmp_path):
    engine = HypothesisEvolutionEngine(tmp_path / "negative.sqlite")
    engine.compare("ev-10", candidates(), evidence(), error_tolerance=0.01)
    payload = engine.history()[0]
    assert payload["evidence"][0]["provenance_id"] == "obs-1"
    assert payload["result"]["assessments"][0]["status"] == "CONSISTENT_WITH_EVIDENCE"
    assert payload["result"]["assessments"][1]["status"] == "CONTRADICTED_BY_EVIDENCE"
