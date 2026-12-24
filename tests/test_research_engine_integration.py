import pytest

from imia.adaptive_research import ResearchPlan, ResearchTask, add_research_task, select_next_task
from imia.agent_runtime import MockProvider
from imia.research_engine_integration import (
    enqueue_gap_hypotheses,
    execute_agent_research_task,
    proposal_follow_up_tasks,
)


def test_gap_hypotheses_become_queued_investigations():
    report = {
        "topology": {
            "missing_nodes": ["cell-cycle-regulator"],
            "missing_edges": [["gene-a", "protein-b", "regulates", True]],
        }
    }
    plan, hypotheses = enqueue_gap_hypotheses(ResearchPlan(), report, limit=2)
    assert len(hypotheses) == 2
    assert len(plan.tasks) == 2
    assert all(task.status == "QUEUED" for task in plan.tasks)
    assert all(task.evidence_state == "HYPOTHESIZED" for task in plan.tasks)
    assert all(task.task_type == "HYPOTHESIS_INVESTIGATION" for task in plan.tasks)


def test_gap_hypothesis_limit_is_respected():
    report = {"topology": {"missing_nodes": ["a", "b"], "missing_edges": []}}
    plan, hypotheses = enqueue_gap_hypotheses(ResearchPlan(), report, limit=1)
    assert len(plan.tasks) == len(hypotheses) == 1


def test_existing_agent_runtime_executes_selected_task_as_proposals_only():
    plan = add_research_task(ResearchPlan(), ResearchTask("task-1", "Investigate a gap"))
    selected = select_next_task(plan)
    task_data = selected["selected"]
    task = ResearchTask(**task_data)
    result = execute_agent_research_task(MockProvider(), task)
    assert result["completed"]
    assert len(result["proposals"]) == 5
    assert result["epistemic_status"] == "PROPOSED"
    assert result["knowledge_promoted"] is False
    assert result["scientific_truth_established"] is False


def test_agent_task_must_be_running():
    task = ResearchTask("task-2", "Question")
    with pytest.raises(ValueError, match="RUNNING"):
        execute_agent_research_task(MockProvider(), task)


def test_agent_proposals_become_review_tasks_not_findings():
    result = {
        "task_id": "task-3",
        "proposals": [
            {"role": "research", "statement": "Investigate mechanism X", "evidence_ids": []},
            {"role": "red_team", "statement": "Try to falsify mechanism X", "evidence_ids": []},
        ],
    }
    followups = proposal_follow_up_tasks("task-3", result)
    assert len(followups) == 2
    assert all(task.parent_task_id == "task-3" for task in followups)
    assert all(task.evidence_state == "UNVERIFIED" for task in followups)
    assert all(task.task_type.startswith("AGENT_PROPOSAL_REVIEW_") for task in followups)


def test_invalid_or_duplicate_proposal_roles_fail_closed():
    result = {
        "task_id": "task-4",
        "proposals": [
            {"role": "research", "statement": "One"},
            {"role": "research", "statement": "Duplicate role"},
        ],
    }
    with pytest.raises(ValueError, match="unique"):
        proposal_follow_up_tasks("task-4", result)
