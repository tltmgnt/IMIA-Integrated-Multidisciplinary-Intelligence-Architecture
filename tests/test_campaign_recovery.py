import copy

from imia.campaign_recovery import (
    PROPOSAL_SCHEMA, accept_follow_up_proposal, load_and_restore_campaign,
    propose_follow_ups, restore_campaign,
)
from imia.research_campaign import (
    ResearchHypothesis, ResearchQuestion, create_campaign, register_question,
    register_hypothesis,
)
from imia.experiment_research_integration import ComputationalExperimentSpec
from imia.experiment_design import ExperimentDesignCandidate
from imia.research_campaign import register_candidate, rank_and_enqueue, execute_next
from imia.campaign_store import CampaignStore


def sample_campaign():
    campaign = create_campaign("recovery-1", budget=10)
    campaign = register_question(campaign, ResearchQuestion("q1", "Does the encoded model admit a solution?"))
    campaign = register_hypothesis(campaign, ResearchHypothesis("h1", "q1", "A feasible state exists."))
    candidate = ExperimentDesignCandidate(
        candidate_id="c1", hypothesis_id="h1",
        spec=ComputationalExperimentSpec(
            task_id="t1", question="bounded feasibility",
            problem={
                "problem_id": "recovery-feasible",
                "title": "Small bounded optimization",
                "variables": {"x": {"min": 0, "max": 3}, "y": {"min": 0, "max": 3}},
                "objective": {"sense": "max", "coefficients": {"x": 2, "y": 1}},
                "constraints": [{"name": "capacity", "coefficients": {"x": 1, "y": 1}, "sense": "<=", "rhs": 3}],
            },
            max_states=10, software_version="test", environment={}, estimated_cost=1,
        ),
        assumptions=("finite integer domain",), variables=("x",),
        expected_outcomes=("candidate", "none"), measured_outputs=("status",),
        expected_information_gain=0.7, hypothesis_relevance=0.8,
        execution_feasibility=0.9, risk=0.1,
    )
    campaign = register_candidate(campaign, candidate)
    campaign, _ = rank_and_enqueue(campaign)
    return campaign


def test_full_campaign_snapshot_round_trips_to_validated_objects():
    original = sample_campaign()
    restored, report = restore_campaign(original.to_dict())
    assert restored == original
    assert report.recoverable is True
    assert report.queued_task_ids == ("t1",)
    assert report.execution_resumed is False


def test_incomplete_legacy_candidate_spec_fails_closed_with_diagnostic():
    payload = sample_campaign().to_dict()
    payload["candidates"][0]["spec"] = {"task_id": "t1"}
    restored, report = restore_campaign(payload)
    assert restored is None
    assert report.recoverable is False
    assert "incomplete spec fields" in report.errors[0]
    assert "re-register this candidate explicitly" in report.errors[0]


def test_invalid_question_hypothesis_candidate_lineage_is_rejected():
    payload = sample_campaign().to_dict()
    payload["hypotheses"][0]["question_id"] = "missing"
    restored, report = restore_campaign(payload)
    assert restored is None
    assert "unknown question" in report.errors[0]


def test_invalid_event_sequence_is_rejected():
    payload = sample_campaign().to_dict()
    payload["events"][0]["sequence"] = 8
    restored, report = restore_campaign(payload)
    assert restored is None
    assert "event sequence" in report.errors[0]


def test_interrupted_running_task_is_reported_without_execution():
    campaign = sample_campaign()
    payload = campaign.to_dict()
    payload["plan"]["tasks"][0]["status"] = "RUNNING"
    payload["plan"]["reserved"] = 1
    restored, report = restore_campaign(payload)
    assert restored is not None
    assert report.interrupted_task_ids == ("t1",)
    assert report.tasks_requiring_operator_decision == ("t1",)
    assert report.execution_resumed is False
    assert report.experiments_rerun is False


def test_follow_up_proposal_is_evidence_linked_and_does_not_mutate_campaign():
    campaign = sample_campaign()
    campaign, result = execute_next(campaign)
    proposals = propose_follow_ups(campaign)
    assert len(proposals) == 1
    proposal = proposals[0]
    assert proposal["schema"] == PROPOSAL_SCHEMA
    assert proposal["task_registered"] is False
    assert proposal["execution_started"] is False
    assert any(ref.startswith("result:t1") for ref in proposal["evidence_refs"])
    assert campaign.plan.tasks[-1].task_id == "t1"
    assert result["knowledge_promoted"] is False


def test_follow_up_requires_explicit_operator_acceptance():
    campaign = sample_campaign()
    campaign, _ = execute_next(campaign)
    proposal = propose_follow_ups(campaign)[0]
    revised = accept_follow_up_proposal(campaign, proposal, accepted_by="operator-1")
    assert revised.plan.tasks[-1].task_id == proposal["proposal_id"]
    assert revised.plan.tasks[-1].status == "QUEUED"
    assert revised.events[-1].event_type == "FOLLOW_UP_PROPOSAL_ACCEPTED"
    assert revised.plan.tasks[-1].status != "RUNNING"


def test_proposal_from_another_campaign_is_rejected():
    campaign = sample_campaign()
    campaign, _ = execute_next(campaign)
    proposal = copy.deepcopy(propose_follow_ups(campaign)[0])
    proposal["campaign_id"] = "other"
    try:
        accept_follow_up_proposal(campaign, proposal, accepted_by="operator")
    except ValueError as exc:
        assert "different campaign" in str(exc)
    else:
        raise AssertionError("foreign proposal should be rejected")


def test_recovery_rejects_evaluation_without_retained_result():
    payload = sample_campaign().to_dict()
    payload["evaluations"] = [{
        "schema": "imia.experiment-evaluation.v1", "task_id": "t1",
    }]
    restored, report = restore_campaign(payload)
    assert restored is None
    assert "no retained result" in report.errors[0]



def test_store_load_validates_snapshot_before_campaign_rehydration(tmp_path):
    campaign = sample_campaign()
    store = CampaignStore(tmp_path / "campaigns.sqlite3")
    store.save(campaign, expected_version=0)
    snapshot, restored, report = load_and_restore_campaign(store, "recovery-1")
    assert snapshot.version == 1
    assert restored == campaign
    assert report.recoverable is True


def test_store_load_returns_recovery_failure_for_unknown_campaign_schema(tmp_path):
    store = CampaignStore(tmp_path / "campaigns.sqlite3")
    store.save({"schema": "test.v1", "campaign_id": "stored"}, expected_version=0)
    snapshot, restored, report = load_and_restore_campaign(store, "stored")
    assert snapshot.campaign_id == "stored"
    assert restored is None
    assert report.recoverable is False
    assert "unsupported campaign schema" in report.errors[0]



def test_modified_proposal_cannot_be_accepted():
    campaign = sample_campaign()
    campaign, _ = execute_next(campaign)
    proposal = copy.deepcopy(propose_follow_ups(campaign)[0])
    proposal["evidence_refs"] = ["result:unrelated"]
    try:
        accept_follow_up_proposal(campaign, proposal, accepted_by="operator")
    except ValueError as exc:
        assert "does not exactly match" in str(exc)
    else:
        raise AssertionError("modified proposal should be rejected")



def test_hypothesis_assumptions_restore_as_immutable_tuple():
    campaign = sample_campaign()
    payload = campaign.to_dict()
    payload["hypotheses"][0]["assumptions"] = ["finite search space"]
    restored, report = restore_campaign(payload)
    assert report.recoverable is True
    assert restored.hypotheses[0].assumptions == ("finite search space",)


def test_result_for_unenqueued_candidate_is_rejected():
    payload = sample_campaign().to_dict()
    payload["enqueued_candidate_ids"] = []
    payload["results"] = [{"task_id": "t1", "outcome": "COMPLETED"}]
    restored, report = restore_campaign(payload)
    assert restored is None
    assert "never enqueued" in report.errors[0]


def test_duplicate_result_for_task_is_rejected():
    campaign, result = execute_next(sample_campaign())
    payload = campaign.to_dict()
    payload["results"] = [result, copy.deepcopy(result)]
    restored, report = restore_campaign(payload)
    assert restored is None
    assert "duplicate result" in report.errors[0]


def test_duplicate_evaluation_for_task_is_rejected():
    campaign, result = execute_next(sample_campaign())
    from imia.experiment_evaluation import ExperimentOutcomeForecast, evaluate_experiment_result
    forecast = ExperimentOutcomeForecast(
        task_id="t1", expected_status="COMPLETED",
        expected_objective=None, confidence=0.5, rationale="test",
    )
    campaign, evaluation = evaluate_experiment_result(campaign, "t1", forecast)
    payload = campaign.to_dict()
    payload["evaluations"] = [evaluation, copy.deepcopy(evaluation)]
    restored, report = restore_campaign(payload)
    assert restored is None
    assert "duplicate evaluation" in report.errors[0]
