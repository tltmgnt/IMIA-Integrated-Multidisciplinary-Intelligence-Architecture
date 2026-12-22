import pytest
from imia.hypothesis_experiment_engine import build_discovery_plans


def sample_gap():
    return {"topology": {"missing_nodes": ["protein-X"],
        "missing_edges": [["gene-A", "protein-X", "encodes", True]]}}


def complete_protocol():
    return {"measurement": "Quantify protein-X using validated assay Y.",
        "positive_prediction": "Signal exceeds preregistered detection threshold.",
        "null_prediction": "Signal remains at or below detection threshold.",
        "falsification_criterion": "Two blinded replicates remain below threshold.",
        "control": "Positive and negative assay controls.",
        "sample_size_rationale": "Power analysis using pilot variance.",
        "preregistered": True}


def test_generates_competing_hypotheses_for_each_gap():
    result = build_discovery_plans(sample_gap())
    assert result["plan_count"] == 2
    assert [p["gap_id"] for p in result["plans"]] == ["NODE-1", "EDGE-1"]
    assert {h["role"] for h in result["plans"][0]["hypotheses"]} == {"alternative", "null"}


def test_protocol_ready_only_when_all_fields_are_explicit():
    result = build_discovery_plans(sample_gap(),
        protocol_by_gap={"NODE-1": complete_protocol()})
    design = result["plans"][0]["experiment_design"]
    assert design["status"] == "READY_FOR_EXPERT_REVIEW"
    assert design["missing_required_fields"] == []
    assert design["execution_status"] == "NOT_EXECUTED"


def test_missing_protocol_fields_remain_incomplete():
    result = build_discovery_plans(sample_gap(),
        protocol_by_gap={"NODE-1": {"measurement": "Assay Y"}})
    design = result["plans"][0]["experiment_design"]
    assert design["status"] == "INCOMPLETE_PROTOCOL"
    assert "falsification_criterion" in design["missing_required_fields"]


def test_engine_does_not_claim_acceptance_or_create_evidence():
    result = build_discovery_plans(sample_gap(),
        protocol_by_gap={"NODE-1": complete_protocol()})
    assert result["governance"]["scientific_acceptance"] == "NOT_EVALUATED"
    assert result["governance"]["evidence_created"] is False


def test_rejects_malformed_gap_and_protocol_inputs():
    with pytest.raises(ValueError):
        build_discovery_plans({"topology": {"missing_nodes": "not-a-list"}})
    with pytest.raises(ValueError):
        build_discovery_plans(sample_gap(), limit=-1)
    with pytest.raises(ValueError):
        build_discovery_plans(sample_gap(), protocol_by_gap=[])


def test_limit_is_enforced_deterministically():
    result = build_discovery_plans(sample_gap(), limit=1)
    assert result["plan_count"] == 1
    assert result["plans"][0]["gap_id"] == "NODE-1"
