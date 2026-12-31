"""Regression tests for the host-governed ResearchOS vertical workflow."""
import json
from pathlib import Path

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.research_event_store import ResearchEventIntegrityError, ResearchEventStore
from imia.researchos_vertical_workflow import ResearchOSVerticalWorkflow, WorkflowBlocked


def _workflow(
    tmp_path, *, approved=True, authorized=True, action_calls=None,
    store=None, session_id="vertical-session", agent_calls=None,
    approval_calls=None, authorization_calls=None, signing_key=None,
    adapter_capabilities=None, capability_verifier=None,
):
    key = signing_key or Ed25519PrivateKey.generate()
    calls = action_calls if action_calls is not None else []
    agent_history = agent_calls if agent_calls is not None else []
    approval_history = approval_calls if approval_calls is not None else []
    authorization_history = authorization_calls if authorization_calls is not None else []
    request = {"question": "Evaluate a bounded research proposal", "scope": "local-only"}

    def agent(_request):
        agent_history.append("called")
        return {"claim": "The proposed bounded workflow is suitable for review",
                "action": "RECORD_RESEARCH_PLAN", "payload": {"plan_id": "plan-1"}}

    def human_approval(context):
        approval_history.append("called")
        return {"approved": approved, "request_digest": context["request_digest"],
                "proposal_digest": context["proposal_digest"],
                "action": context["action"], "actor": "human-reviewer",
                "approval_id": "approval-001"}

    def authorize(_context):
        authorization_history.append("called")
        return authorized

    def execute(action, payload, idempotency_key):
        calls.append((action, dict(payload), idempotency_key))
        return {"accepted": True, "action": action}

    capabilities = adapter_capabilities if adapter_capabilities is not None else {
        "schema": "researchos.action-adapter-capabilities.v1",
        "adapter_id": "test-idempotent-adapter",
        "contract_version": "1",
        "atomic_idempotency": True,
        "original_result_replay": True,
    }
    verifier = capability_verifier if capability_verifier is not None else (
        lambda descriptor: descriptor["atomic_idempotency"] is True
        and descriptor["original_result_replay"] is True
    )
    workflow = ResearchOSVerticalWorkflow(
        event_store=store or ResearchEventStore(tmp_path / "events.sqlite3"),
        session_id=session_id, agent=agent,
        human_approval=human_approval, authorize=authorize,
        execute_action=execute, adapter_capabilities=capabilities,
        verify_adapter_capabilities=verifier,
        signing_key=key, trusted_public_key=key.public_key(), key_id="test-runner-key",
    )
    return workflow, request, calls, agent_history, approval_history, authorization_history


def test_vertical_workflow_requires_human_approval_before_action(tmp_path):
    workflow, request, calls, *_ = _workflow(tmp_path, approved=False)
    with pytest.raises(WorkflowBlocked, match="human approval"):
        workflow.run(request)
    assert calls == []
    events = workflow.store.read_events("vertical-session")
    assert any(event["event_type"] == "HUMAN_APPROVAL_DENIED" for event in events)
    assert not any(event["event_type"] == "ACTION_COMPLETED" for event in events)


def test_vertical_workflow_requires_host_authorization_after_human_approval(tmp_path):
    workflow, request, calls, *_ = _workflow(tmp_path, authorized=False)
    with pytest.raises(WorkflowBlocked, match="host authorization"):
        workflow.run(request)
    assert calls == []
    events = workflow.store.read_events("vertical-session")
    names = [event["event_type"] for event in events]
    assert names.index("HUMAN_APPROVAL_RECORDED") < names.index("HOST_AUTHORIZATION_DENIED")
    assert "ACTION_COMPLETED" not in names


def test_vertical_workflow_records_signed_evidence_and_executes_after_both_gates(tmp_path):
    workflow, request, calls, *_ = _workflow(tmp_path)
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
    assert names.index("HOST_AUTHORIZATION_GRANTED") < names.index("ACTION_INTENT_RECORDED")
    assert names.index("ACTION_INTENT_RECORDED") < names.index("ACTION_COMPLETED")


def test_completed_session_replay_does_not_execute_action_twice(tmp_path):
    workflow, request, calls, *_ = _workflow(tmp_path)
    first = workflow.run(request)
    second = workflow.run(request)
    assert first["status"] == "COMPLETED"
    assert second["status"] == "COMPLETED_REPLAY"
    assert len(calls) == 1
    assert second["audit_valid"] is True


def test_restart_after_uncertain_external_effect_reuses_proposal_approval_and_idempotency_key(tmp_path):
    store = ResearchEventStore(tmp_path / "restart-events.sqlite3")
    external_effects = {}
    adapter_keys = []
    agent_calls = []
    approval_calls = []
    authorization_calls = []
    signing_key = Ed25519PrivateKey.generate()

    def first_attempt(action, payload, key):
        adapter_keys.append(key)
        external_effects.setdefault(key, {"accepted": True, "action": action})
        raise RuntimeError("simulated worker loss after external effect")

    first, request, _, *_ = _workflow(
        tmp_path, store=store, action_calls=[],
        agent_calls=agent_calls, approval_calls=approval_calls,
        authorization_calls=authorization_calls, signing_key=signing_key,
    )
    first.execute_action = first_attempt
    with pytest.raises(WorkflowBlocked, match="outcome is uncertain"):
        first.run(request)

    first_events = store.read_events("vertical-session")
    first_names = [event["event_type"] for event in first_events]
    assert "ACTION_INTENT_RECORDED" in first_names
    assert "ACTION_OUTCOME_UNKNOWN" in first_names
    assert "ACTION_COMPLETED" not in first_names

    def idempotent_retry(action, payload, key):
        adapter_keys.append(key)
        return external_effects.setdefault(key, {"accepted": True, "action": action})

    restarted, _, _, *_ = _workflow(
        tmp_path, store=store, action_calls=[],
        agent_calls=agent_calls, approval_calls=approval_calls,
        authorization_calls=authorization_calls, signing_key=signing_key,
    )
    restarted.execute_action = idempotent_retry
    result = restarted.run(request)

    assert result["status"] == "COMPLETED"
    assert result["audit_valid"] is True
    assert adapter_keys[0] == adapter_keys[1]
    assert len(external_effects) == 1
    assert len(agent_calls) == 1
    assert len(approval_calls) == 1
    assert len(authorization_calls) == 2  # re-authorized on restart
    names = [event["event_type"] for event in store.read_events("vertical-session")]
    assert names.index("ACTION_INTENT_RECORDED") < names.index("ACTION_OUTCOME_UNKNOWN")
    assert names.index("ACTION_OUTCOME_UNKNOWN") < names.index("ACTION_COMPLETED")


def test_repeated_action_failures_have_distinct_attempts_and_stable_idempotency_key(tmp_path):
    store = ResearchEventStore(tmp_path / "multi-retry-events.sqlite3")
    signing_key = Ed25519PrivateKey.generate()
    authorization_calls = []
    agent_calls = []
    approval_calls = []
    adapter_calls = []

    def flaky_adapter(action, payload, key):
        adapter_calls.append((action, dict(payload), key))
        if len(adapter_calls) == 1:
            raise ValueError("first transient failure")
        if len(adapter_calls) == 2:
            raise TimeoutError("second transient failure")
        return {"accepted": True, "action": action}

    request = {"question": "Evaluate a bounded research proposal", "scope": "local-only"}
    for attempt in range(3):
        workflow, _, _, _, _, _ = _workflow(
            tmp_path, store=store, action_calls=[],
            agent_calls=agent_calls, approval_calls=approval_calls,
            authorization_calls=authorization_calls, signing_key=signing_key,
        )
        workflow.execute_action = flaky_adapter
        if attempt < 2:
            with pytest.raises(WorkflowBlocked, match="outcome is uncertain"):
                workflow.run(request)
        else:
            result = workflow.run(request)
    assert result["status"] == "COMPLETED"
    assert result["audit_valid"] is True
    assert len(agent_calls) == 1
    assert len(approval_calls) == 1
    assert len(authorization_calls) == 3
    assert len({call[2] for call in adapter_calls}) == 1

    events = store.read_events("vertical-session")
    intents = [event for event in events if event["event_type"] == "ACTION_INTENT_RECORDED"]
    unknown = [event for event in events if event["event_type"] == "ACTION_OUTCOME_UNKNOWN"]
    assert [event["payload"]["attempt_number"] for event in intents] == [1, 2, 3]
    assert [event["payload"]["attempt_number"] for event in unknown] == [1, 2]
    assert [event["payload"]["exception_type"] for event in unknown] == [
        "ValueError", "TimeoutError",
    ]
    assert len({event["payload"]["atomic_identity"] for event in intents}) == 3
    assert len({event["payload"]["atomic_identity"] for event in unknown}) == 2
    assert all(event["payload"]["idempotency_key"] == adapter_calls[0][2]
               for event in intents + unknown)
    completed = [event for event in events if event["event_type"] == "ACTION_COMPLETED"]
    assert [event["payload"]["attempt_number"] for event in completed] == [3]
    assert completed[0]["payload"]["idempotency_key"] == adapter_calls[0][2]


def test_malformed_adapter_result_is_durable_uncertain_outcome_and_retryable(tmp_path):
    store = ResearchEventStore(tmp_path / "malformed-result-events.sqlite3")
    signing_key = Ed25519PrivateKey.generate()
    first, request, _, *_ = _workflow(
        tmp_path, store=store, signing_key=signing_key,
    )
    with pytest.raises(WorkflowBlocked, match="outcome is uncertain"):
        first.execute_action = lambda *_: ["not", "a", "mapping"]
        first.run(request)

    events = store.read_events("vertical-session")
    intent = next(e for e in events if e["event_type"] == "ACTION_INTENT_RECORDED")
    unknown = next(e for e in events if e["event_type"] == "ACTION_OUTCOME_UNKNOWN")
    assert unknown["payload"]["attempt_number"] == 1
    assert unknown["payload"]["failure_stage"] == "result_validation"
    assert unknown["payload"]["exception_type"] == "TypeError"
    assert unknown["payload"]["atomic_identity"].endswith("attempt-000001")
    assert intent["payload"]["idempotency_key"] == unknown["payload"]["idempotency_key"]
    assert not any(e["event_type"] == "ACTION_COMPLETED" for e in events)

    restarted, _, calls, *_ = _workflow(
        tmp_path, store=store, signing_key=signing_key,
    )
    result = restarted.run(request)
    assert result["status"] == "COMPLETED"
    assert len(calls) == 1
    final_events = store.read_events("vertical-session")
    completed = next(e for e in final_events if e["event_type"] == "ACTION_COMPLETED")
    assert completed["payload"]["attempt_number"] == 2
    assert completed["payload"]["idempotency_key"] == intent["payload"]["idempotency_key"]


def test_process_interrupt_after_intent_is_recovered_as_new_attempt(tmp_path):
    store = ResearchEventStore(tmp_path / "interrupted-attempt-events.sqlite3")
    signing_key = Ed25519PrivateKey.generate()
    first, request, *_ = _workflow(tmp_path, store=store, signing_key=signing_key)
    first.execute_action = lambda *_: (_ for _ in ()).throw(KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        first.run(request)

    events = store.read_events("vertical-session")
    assert [e["payload"]["attempt_number"] for e in events
            if e["event_type"] == "ACTION_INTENT_RECORDED"] == [1]
    assert not any(e["event_type"] == "ACTION_OUTCOME_UNKNOWN" for e in events)
    assert not any(e["event_type"] == "ACTION_COMPLETED" for e in events)

    restarted, _, calls, *_ = _workflow(
        tmp_path, store=store, signing_key=signing_key,
    )
    result = restarted.run(request)
    assert result["status"] == "COMPLETED"
    assert len(calls) == 1
    events = store.read_events("vertical-session")
    assert [e["payload"]["attempt_number"] for e in events
            if e["event_type"] == "ACTION_INTENT_RECORDED"] == [1, 2]
    assert [e["payload"]["attempt_number"] for e in events
            if e["event_type"] == "ACTION_COMPLETED"] == [2]


def test_duplicate_attempt_number_in_verified_event_history_blocks_retry(tmp_path):
    store = ResearchEventStore(tmp_path / "duplicate-attempt-events.sqlite3")
    signing_key = Ed25519PrivateKey.generate()
    workflow, request, _, *_ = _workflow(tmp_path, store=store, signing_key=signing_key)
    workflow.execute_action = lambda *_: (_ for _ in ()).throw(RuntimeError("uncertain"))
    with pytest.raises(WorkflowBlocked, match="outcome is uncertain"):
        workflow.run(request)

    intent = next(e for e in store.read_events("vertical-session")
                  if e["event_type"] == "ACTION_INTENT_RECORDED")
    workflow._record(
        "ACTION_INTENT_RECORDED",
        {"attempt_number": 1, "idempotency_key": intent["payload"]["idempotency_key"]},
        identity_suffix="adversarial-duplicate",
    )
    restarted, _, calls, *_ = _workflow(
        tmp_path, store=store, signing_key=signing_key,
    )
    with pytest.raises(WorkflowBlocked, match="attempt number is duplicated"):
        restarted.run(request)
    assert calls == []


def test_outcome_identity_mismatch_blocks_retry(tmp_path):
    store = ResearchEventStore(tmp_path / "mismatched-outcome-events.sqlite3")
    signing_key = Ed25519PrivateKey.generate()
    workflow, request, _, *_ = _workflow(tmp_path, store=store, signing_key=signing_key)
    workflow.execute_action = lambda *_: (_ for _ in ()).throw(RuntimeError("uncertain"))
    with pytest.raises(WorkflowBlocked, match="outcome is uncertain"):
        workflow.run(request)

    intent = next(
        event for event in store.read_events("vertical-session")
        if event["event_type"] == "ACTION_INTENT_RECORDED"
    )
    workflow._record(
        "ACTION_OUTCOME_UNKNOWN",
        {
            "attempt_number": 2,
            "idempotency_key": intent["payload"]["idempotency_key"],
        },
        identity_suffix="attempt-000002",
    )
    restarted, _, calls, *_ = _workflow(
        tmp_path, store=store, signing_key=signing_key,
    )
    with pytest.raises(WorkflowBlocked, match="does not match its durable action intent"):
        restarted.run(request)
    assert calls == []


def test_corrupt_event_store_quarantines_restart_before_adapter_call(tmp_path):
    import sqlite3

    database = tmp_path / "corrupt-recovery-events.sqlite3"
    store = ResearchEventStore(database)
    signing_key = Ed25519PrivateKey.generate()
    first, request, _, *_ = _workflow(
        tmp_path, store=store, signing_key=signing_key,
    )
    first.execute_action = lambda *_: (_ for _ in ()).throw(RuntimeError("uncertain"))
    with pytest.raises(WorkflowBlocked, match="outcome is uncertain"):
        first.run(request)

    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE research_events SET event_json = ? WHERE session_id = ? AND sequence = 0",
            ('{"tampered":true}', "vertical-session"),
        )
    restarted, _, calls, *_ = _workflow(
        tmp_path, store=store, signing_key=signing_key,
    )
    with pytest.raises(ResearchEventIntegrityError):
        restarted.run(request)
    assert calls == []


def test_component_eventuality_overlay_is_schema_valid_and_never_overstates_coverage():
    root = Path(__file__).resolve().parents[1]
    catalog_path = root / "research/p-vs-np/eventuality/RESEARCHOS_VERTICAL_WORKFLOW_EVENTUALITY.json"
    schema_path = root / "research/p-vs-np/eventuality/RESEARCHOS_VERTICAL_WORKFLOW_EVENTUALITY.schema.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    from jsonschema import Draft202012Validator

    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(catalog)
    ids = [event["event_id"] for event in catalog["events"]]
    assert len(ids) == len(set(ids)) == 12
    for event in catalog["events"]:
        assert event["classification_status"] == "UNCLASSIFIED"
        assert (root / event["test_reference"].split("::", 1)[0]).is_file()
        assert "UNCLASSIFIED" in catalog["canonical_mapping"]
        for status in event["coverage"].values():
            assert status in {
                "NOT_IMPLEMENTED", "NOT_TESTED", "PASS", "FAIL", "BLOCKED",
                "NOT_APPLICABLE",
            }
            if status == "PASS":
                assert event.get("implementation_reference")
                assert event.get("tested_commit_sha")


def test_idempotency_key_drift_in_attempt_history_blocks_adapter(tmp_path):
    store = ResearchEventStore(tmp_path / "key-drift-events.sqlite3")
    signing_key = Ed25519PrivateKey.generate()
    workflow, request, _, *_ = _workflow(tmp_path, store=store, signing_key=signing_key)
    workflow.execute_action = lambda *_: (_ for _ in ()).throw(RuntimeError("uncertain"))
    with pytest.raises(WorkflowBlocked, match="outcome is uncertain"):
        workflow.run(request)

    workflow._record(
        "ACTION_INTENT_RECORDED",
        {"attempt_number": 2, "idempotency_key": "tampered-idempotency-key"},
        identity_suffix="attempt-000002",
    )
    restarted, _, calls, *_ = _workflow(
        tmp_path, store=store, signing_key=signing_key,
    )
    with pytest.raises(WorkflowBlocked, match="idempotency key changed"):
        restarted.run(request)
    assert calls == []


def test_legacy_intent_and_uncertain_outcome_resume_as_next_attempt(tmp_path):
    store = ResearchEventStore(tmp_path / "legacy-attempt-events.sqlite3")
    workflow, _, _, *_ = _workflow(tmp_path, store=store)
    # Model the exact pre-PR-1227 event identity/payload contract.
    workflow._record(
        "ACTION_INTENT_RECORDED",
        {"idempotency_key": "legacy-stable-key"},
    )
    workflow._record(
        "ACTION_OUTCOME_UNKNOWN",
        {"idempotency_key": "legacy-stable-key"},
    )
    assert workflow._next_action_attempt("legacy-stable-key") == 2


def test_legacy_intent_without_outcome_resumes_as_next_attempt(tmp_path):
    store = ResearchEventStore(tmp_path / "legacy-intent-events.sqlite3")
    workflow, _, _, *_ = _workflow(tmp_path, store=store)
    workflow._record(
        "ACTION_INTENT_RECORDED",
        {"idempotency_key": "legacy-stable-key"},
    )
    assert workflow._next_action_attempt("legacy-stable-key") == 2


def test_adapter_capability_contract_is_host_verified_before_action_intent(tmp_path):
    workflow, request, calls, *_ = _workflow(tmp_path)
    result = workflow.run(request)
    assert result["status"] == "COMPLETED"
    events = workflow.store.read_events("vertical-session")
    names = [event["event_type"] for event in events]
    assert names.index("ACTION_ADAPTER_CAPABILITY_VERIFIED") < names.index("ACTION_INTENT_RECORDED")
    capability = next(e for e in events if e["event_type"] == "ACTION_ADAPTER_CAPABILITY_VERIFIED")
    assert capability["payload"]["host_policy_verified"] is True
    assert capability["payload"]["atomic_idempotency"] is True
    assert capability["payload"]["original_result_replay"] is True
    assert len(calls) == 1


def test_adapter_capability_rejection_blocks_before_external_side_effect(tmp_path):
    workflow, request, calls, *_ = _workflow(tmp_path)
    workflow.verify_adapter_capabilities = lambda _descriptor: False
    with pytest.raises(WorkflowBlocked, match="host-verified atomic idempotency"):
        workflow.run(request)
    assert calls == []
    events = workflow.store.read_events("vertical-session")
    assert any(e["event_type"] == "ACTION_ADAPTER_CAPABILITY_REJECTED" for e in events)
    assert not any(e["event_type"] == "ACTION_INTENT_RECORDED" for e in events)


def test_adapter_capability_verifier_exception_fails_closed(tmp_path):
    workflow, request, calls, *_ = _workflow(tmp_path)
    def unavailable(_descriptor):
        raise RuntimeError("host policy service unavailable")
    workflow.verify_adapter_capabilities = unavailable
    with pytest.raises(WorkflowBlocked, match="capability verification failed"):
        workflow.run(request)
    assert calls == []
    assert any(
        e["event_type"] == "ACTION_ADAPTER_CAPABILITY_REJECTED"
        and e["payload"]["exception_type"] == "RuntimeError"
        for e in workflow.store.read_events("vertical-session")
    )


def test_adapter_capability_descriptor_cannot_change_during_recovery(tmp_path):
    signing_key = Ed25519PrivateKey.generate()
    workflow, request, _, *_ = _workflow(tmp_path, signing_key=signing_key)
    workflow.execute_action = lambda *_: (_ for _ in ()).throw(RuntimeError("uncertain"))
    with pytest.raises(WorkflowBlocked, match="outcome is uncertain"):
        workflow.run(request)
    restarted, _, retry_calls, *_ = _workflow(
        tmp_path, store=workflow.store, signing_key=signing_key,
        adapter_capabilities={
            "schema": "researchos.action-adapter-capabilities.v1",
            "adapter_id": "different-adapter",
            "contract_version": "1",
            "atomic_idempotency": True,
            "original_result_replay": True,
        },
    )
    with pytest.raises(WorkflowBlocked, match="descriptor changed across recovery"):
        restarted.run(request)
    assert retry_calls == []


def test_unclassified_runtime_event_is_durable_and_blocks_dependent_execution(tmp_path):
    workflow, request, calls, *_ = _workflow(tmp_path)
    recorded = workflow.record_unclassified_event(
        source="instrument-adapter",
        raw_event={"code": "DEVICE_STATE_77", "value": 1},
        diagnostic="Observed event has no reviewed taxonomy mapping",
        commit_sha="a" * 40,
        artifact_digest="b" * 64,
        prior_state={"state": "READY"},
        proposed_state={"state": "UNKNOWN"},
    )
    assert recorded["event_type"] == "UNCLASSIFIED_EVENT_RECORDED"
    payload = recorded["payload"]
    assert payload["classification"] == "UNCLASSIFIED"
    assert payload["disposition"] == "INVESTIGATION_REQUIRED"
    assert payload["dependent_acceptance"] == "BLOCKED"
    assert payload["clock_trust"] == "HOST_REPORTED_UNVERIFIED"
    assert payload["raw_event"]["code"] == "DEVICE_STATE_77"
    with pytest.raises(WorkflowBlocked, match="unclassified runtime event"):
        workflow.run(request)
    assert calls == []


def test_unclassified_event_recorder_rejects_invalid_commit_identity(tmp_path):
    workflow, _, _, *_ = _workflow(tmp_path)
    with pytest.raises(ValueError, match="commit_sha"):
        workflow.record_unclassified_event(
            source="worker", raw_event={"event": "unknown"},
            diagnostic="missing classification", commit_sha="not-a-sha",
        )
    assert workflow.store.read_events("vertical-session") == []


def test_unclassified_event_recording_failure_surfaces_evidence_loss_and_blocks(tmp_path):
    workflow, _, calls, *_ = _workflow(tmp_path)
    original = workflow.store.append_event_once
    def fail_append(*_args, **_kwargs):
        raise OSError("simulated durable store outage")
    workflow.store.append_event_once = fail_append
    with pytest.raises(WorkflowBlocked, match="could not be durably recorded"):
        workflow.record_unclassified_event(
            source="worker", raw_event={"event": "unknown"},
            diagnostic="unmapped event", commit_sha="c" * 40,
        )
    workflow.store.append_event_once = original
    assert calls == []
    assert workflow.store.read_events("vertical-session") == []


def test_adapter_without_required_capabilities_is_blocked_even_if_verifier_returns_true(tmp_path):
    workflow, request, calls, *_ = _workflow(
        tmp_path,
        adapter_capabilities={
            "schema": "researchos.action-adapter-capabilities.v1",
            "adapter_id": "unsafe-adapter",
            "contract_version": "1",
            "atomic_idempotency": False,
            "original_result_replay": True,
        },
        capability_verifier=lambda _descriptor: True,
    )
    with pytest.raises(WorkflowBlocked, match="does not declare required"):
        workflow.run(request)
    assert calls == []
    assert any(
        e["event_type"] == "ACTION_ADAPTER_CAPABILITY_REJECTED"
        for e in workflow.store.read_events("vertical-session")
    )
