import pytest

from m68_research_question_generation import (
    ResearchQuestionError,
    ResearchQuestionGenerator,
)


def item(identifier="gap-1", kind="evidence_gap", **overrides):
    value = {
        "id": identifier, "kind": kind, "description": "the proposed effect",
        "domain": "materials science", "novelty": 0.8, "uncertainty": 0.9,
        "feasibility": 0.7, "information_gain": 0.95,
        "evidence_needed": ["independent replication", "calibrated measurement"],
        "source_refs": ["m67:finding-2"],
    }
    value.update(overrides)
    return value


def test_generates_ranked_auditable_questions():
    engine = ResearchQuestionGenerator()
    results = engine.generate("campaign-1", [
        item(), item("conflict-1", "contradiction", information_gain=0.4)
    ])
    assert len(results) == 2
    assert results[0]["priority"] >= results[1]["priority"]
    assert results[0]["status"] == "CANDIDATE"
    assert results[0]["source_refs"] == ["m67:finding-2"]
    assert results[0]["evidence_needed"] == ["independent replication", "calibrated measurement"]
    assert "What measurement" in results[0]["question"]


def test_contradiction_template_targets_discriminating_conditions():
    engine = ResearchQuestionGenerator()
    result = engine.generate("c", [item(kind="contradiction")])[0]
    assert "Under what conditions" in result["question"]


def test_weights_are_normalized_and_transparent():
    engine = ResearchQuestionGenerator()
    result = engine.generate("c", [item()], {"novelty": 1, "uncertainty": 1,
        "feasibility": 1, "information_gain": 1})[0]
    assert sum(result["weights"].values()) == pytest.approx(1.0)
    assert result["priority"] == pytest.approx(0.8375)


def test_rejection_is_preserved_in_history():
    engine = ResearchQuestionGenerator()
    question = engine.generate("c", [item()])[0]
    rejected = engine.reject(question["question_id"], "Insufficiently discriminating")
    assert rejected["status"] == "REJECTED"
    assert rejected["rejection_reason"] == "Insufficiently discriminating"
    assert engine.history(question["question_id"])[-1]["event_type"] == "REJECTED"


def test_invalid_score_is_rejected():
    engine = ResearchQuestionGenerator()
    with pytest.raises(ResearchQuestionError):
        engine.generate("c", [item(uncertainty=1.1)])


def test_reject_requires_reason_and_candidate_status():
    engine = ResearchQuestionGenerator()
    question = engine.generate("c", [item()])[0]
    with pytest.raises(ResearchQuestionError):
        engine.reject(question["question_id"], "")
    engine.reject(question["question_id"], "duplicate")
    with pytest.raises(ResearchQuestionError):
        engine.reject(question["question_id"], "again")


def test_campaign_filter_and_unknown_id():
    engine = ResearchQuestionGenerator()
    question = engine.generate("c1", [item()])[0]
    assert len(engine.list_questions("c1")) == 1
    assert engine.list_questions("c2") == []
    with pytest.raises(ResearchQuestionError):
        engine.get("missing")
