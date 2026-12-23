"""Regression tests for M72 evidence-guided hypothesis engine."""
import pytest

from m72_evidence_guided_hypothesis_engine import (
    EvidenceGuidedHypothesisEngine, HypothesisError, PriorityWeights,
)


def make_engine(tmp_path):
    return EvidenceGuidedHypothesisEngine(tmp_path / "m72.sqlite")


def add_hypothesis(engine, hid="h1"):
    return engine.create_hypothesis(
        hid, "A candidate mathematical relationship holds under stated conditions.",
        ["assumption A"], ["prediction P"], ["counterexample satisfying condition C"],
    )


def test_create_hypothesis_requires_predictions_and_falsification(tmp_path):
    with make_engine(tmp_path) as engine:
        with pytest.raises(HypothesisError):
            engine.create_hypothesis("h", "statement", [], [], ["criterion"])
        with pytest.raises(HypothesisError):
            engine.create_hypothesis("h", "statement", [], ["prediction"], [])


def test_evidence_preserves_support_and_contradiction(tmp_path):
    with make_engine(tmp_path) as engine:
        add_hypothesis(engine)
        engine.add_evidence("e1", "h1", "SUPPORTS", "Observed supporting result",
                            0.8, ["dataset:one"])
        engine.add_evidence("e2", "h1", "CONTRADICTS", "Boundary counterexample",
                            1.0, ["artifact:two"], "Finite sample only")
        evidence = engine.evidence("h1")
        assert [item["polarity"] for item in evidence] == ["SUPPORTS", "CONTRADICTS"]
        assert evidence[1]["limitations"] == "Finite sample only"


def test_evidence_requires_provenance_and_valid_quality(tmp_path):
    with make_engine(tmp_path) as engine:
        add_hypothesis(engine)
        with pytest.raises(HypothesisError):
            engine.add_evidence("e1", "h1", "SUPPORTS", "evidence", 0.5, [])
        with pytest.raises(HypothesisError):
            engine.add_evidence("e2", "h1", "SUPPORTS", "evidence", 1.1, ["ref"])


def test_experiment_selection_uses_information_gain_and_cost(tmp_path):
    with make_engine(tmp_path) as engine:
        add_hypothesis(engine, "h1")
        add_hypothesis(engine, "h2")
        engine.propose_experiment("x1", "h1", "Low value test", 0.3, 0.8, 4.0, 0.5)
        engine.propose_experiment("x2", "h2", "High value test", 0.9, 0.9, 1.0, 0.8)
        assert engine.select_experiment()["experiment_id"] == "x2"


def test_recorded_experiment_is_immutable_and_updates_state(tmp_path):
    with make_engine(tmp_path) as engine:
        add_hypothesis(engine)
        engine.propose_experiment("x1", "h1", "Test", 0.8, 0.9, 1.0, 0.5)
        engine.record_experiment("x1", "CONTRADICTS", "result:negative")
        assert engine.get_hypothesis("h1")["state"] == "TESTED"
        with pytest.raises(HypothesisError):
            engine.record_experiment("x1", "SUPPORTS", "result:changed")


def test_adversarial_challenge_and_refinement_are_linked(tmp_path):
    with make_engine(tmp_path) as engine:
        add_hypothesis(engine)
        engine.challenge("h1", "challenge:1", "Boundary case challenges assumption")
        assert engine.get_hypothesis("h1")["state"] == "ADVERSARIALLY_CHALLENGED"
        refined = engine.refine_hypothesis(
            "h1", "h2", "Narrower claim", ["stronger assumption"],
            ["narrow prediction"], ["specified counterexample"],
        )
        assert refined["parent_id"] == "h1"
        assert engine.get_hypothesis("h2")["parent_id"] == "h1"


def test_ranking_is_not_a_truth_probability(tmp_path):
    with make_engine(tmp_path) as engine:
        add_hypothesis(engine)
        ranked = engine.rank_hypotheses(PriorityWeights())
        assert ranked[0]["score_is_truth_probability"] is False
        assert "priority_score" in ranked[0]


def test_persistence_and_event_chain_verification(tmp_path):
    path = tmp_path / "m72.sqlite"
    engine = EvidenceGuidedHypothesisEngine(path)
    add_hypothesis(engine)
    engine.add_evidence("e1", "h1", "SUPPORTS", "evidence", 0.7, ["source:1"])
    assert engine.verify()
    engine.close()
    with EvidenceGuidedHypothesisEngine(path) as reopened:
        assert reopened.get_hypothesis("h1")["state"] == "EVIDENCE_MAPPED"
        assert reopened.verify()
        assert len(reopened.history()) == 2


def test_rejects_invalid_experiment_scores(tmp_path):
    with make_engine(tmp_path) as engine:
        add_hypothesis(engine)
        with pytest.raises(HypothesisError):
            engine.propose_experiment("x", "h1", "Bad score", 1.2, 0.5, 1.0, 0.5)
