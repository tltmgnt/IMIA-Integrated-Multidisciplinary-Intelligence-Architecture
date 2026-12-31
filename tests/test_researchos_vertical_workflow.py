"""Regression tests for the host-governed ResearchOS vertical workflow."""
import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.research_event_store import ResearchEventStore
from imia.researchos_vertical_workflow import ResearchOSVerticalWorkflow, WorkflowBlocked


def _workflow(tmp_path, *, approved=True, authorized=True, action_calls=None):
    key = Ed25519PrivateKey.generate()
    calls = action_calls if action_calls is not None else []
    request = {"question": "Evaluate a bounded research proposal", "scope": "local-only"}

    def agent(_request):
        return {"claim": "The proposed bounded workflow is suitable for review",
                "action": "RECORD_RESEARCH_PLAN", "payload": {"plan_id": "plan-1"}}

    def human_approval(context):
        return {"approved": approved, "request_digest": context["request_digest"],
                "proposal_digest": context["proposal_digest"],
                "action": context["action"], "actor": "human-reviewer",
                "approval_id": "approval-001"}

    def authorize(_context):
        return authorized

    def execute(action, payload, idempotency_key):
        calls.append((action, dict(payload), idempotency_key))
        return {"accepted": True, "action": action}

    workflow = ResearchOSVerticalWorkflow(
        event_store=ResearchEventStore(tmp_path / "events.sqlite3"),
        session_id="vertical-session", agent=agent,
        human_approval=human_approval, authorize=authorize,
        execute_action=execute, signing_key=key,
        trusted_public_key=key.public_key(), key_id="test-runner-key",
    )
    return workflow, request, calls


def test_vertical_workflow_requires_human_approval_before_action(tmp_path):
    workflow, request, calls = _workflow(tmp_path, approved=False)
    with pytest.raises(WorkflowBlocked, match="human approval"):
        workflow.run(request)
    assert calls == []
    events = workflow.store.read_events("vertical-session")
    assert any(event["event_type"] == "HUMAN_APPROVAL_DENIED" for event in events)
    assert not any(event["event_type"] == "ACTION_COMPLETED" for event in events)


def test_vertical_workflow_requires_host_authorization_after_human_approval(tmp_path):
    workflow, request, calls = _workflow(tmp_path, authorized=False)
    with pytest.raises(WorkflowBlocked, match="host authorization"):
        workflow.run(request)
    assert calls == []
    events = workflow.store.read_events("vertical-session")
    names = [event["event_type"] for event in events]
    assert names.index("HUMAN_APPROVAL_RECORDED") < names.index("HOST_AUTHORIZATION_DENIED")
    assert "ACTION_COMPLETED" not in names


def test_vertical_workflow_records_signed_evidence_and_executes_after_both_gates(tmp_path):
    workflow, request, calls = _workflow(tmp_path)
    result = workflow.run(request)
    assert result["status"] == "COMPLETED"
    assert result["audit_valid"] is True
    assert result["tect_status"] == "under_review"
    assert result["scientific_truth_established"] is False
    assert len(calls) == 1
    events = workflow.store.read_events("vertical-session")
    names = [event["event_type"] for event in events]
    assert names.index("SIGNED_EVIDENCE_VERIFIED") < names.index("HUMAN_APPROVAL_RECORDED")
    assert names.index("HUMAN_APPROVAL_RECORDED") < names.index("HOST_AUTHORIZATION_GRANTED")
    assert names.index("HOST_AUTHORIZATION_GRANTED") < names.index("ACTION_COMPLETED")


def test_completed_session_replay_does_not_execute_action_twice(tmp_path):
    workflow, request, calls = _workflow(tmp_path)
    first = workflow.run(request)
    second = workflow.run(request)
    assert first["status"] == "COMPLETED"
    assert second["status"] == "COMPLETED_REPLAY"
    assert len(calls) == 1
    assert second["audit_valid"] is True
