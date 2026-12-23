from dataclasses import replace

import pytest

from imia.approval_registry import ApprovalRegistry, approval_request_digest
from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_planner import ResearchCandidate

KEY = b"test-only-signing-key-with-32-bytes-minimum!!"


def registry(now=100.0, authorized=("alice", "bob")):
    return ApprovalRegistry(
        signing_key=KEY,
        authorize_approver=lambda actor, digest: actor in authorized and len(digest) == 64,
        clock=lambda: now,
    )


def issue(reg, digest, *, expires_at=200.0, approver="alice"):
    return reg.issue(
        request_digest=digest, approver_id=approver,
        reason="Approved bounded research action", expires_at=expires_at,
    )


def test_registry_issues_signed_scoped_record_and_consumes_once():
    reg = registry()
    digest = approval_request_digest({"action": "EXPLORE", "cost": 2})
    record = issue(reg, digest)
    assert record["status"] == "ISSUED"
    assert record["signature"]
    consumed = reg.consume(record["approval_id"], request_digest=digest)
    assert consumed["allowed"]
    assert reg.record_snapshot(record["approval_id"])["status"] == "CONSUMED"
    replay = reg.consume(record["approval_id"], request_digest=digest)
    assert replay["decision"] == "APPROVAL_ALREADY_CONSUMED"
    assert reg.audit_is_valid()


def test_request_mismatch_does_not_consume_valid_record():
    reg = registry()
    digest = approval_request_digest({"action": "EXPLORE", "cost": 2})
    record = issue(reg, digest)
    wrong = reg.consume(
        record["approval_id"],
        request_digest=approval_request_digest({"action": "EXPLORE", "cost": 3}),
    )
    assert wrong["decision"] == "APPROVAL_REQUEST_MISMATCH"
    assert reg.record_snapshot(record["approval_id"])["status"] == "ISSUED"
    assert reg.consume(record["approval_id"], request_digest=digest)["allowed"]


def test_expired_and_not_yet_valid_records_are_rejected():
    reg = registry(now=100)
    digest = approval_request_digest({"action": "external"})
    record = issue(reg, digest, expires_at=101)
    early = reg.consume(record["approval_id"], request_digest=digest, now=99)
    assert early["decision"] == "APPROVAL_NOT_YET_VALID"
    expired = reg.consume(record["approval_id"], request_digest=digest, now=101)
    assert expired["decision"] == "APPROVAL_EXPIRED"
    assert reg.record_snapshot(record["approval_id"])["status"] == "EXPIRED"


def test_revoked_record_cannot_be_consumed():
    reg = registry()
    digest = approval_request_digest({"action": "external"})
    record = issue(reg, digest)
    revoked = reg.revoke(
        record["approval_id"], revoked_by="bob", reason="Scope changed", now=100,
    )
    assert revoked["status"] == "REVOKED"
    result = reg.consume(record["approval_id"], request_digest=digest)
    assert result["decision"] == "APPROVAL_REVOKED"


def test_unauthorized_approver_cannot_issue_or_revoke():
    reg = registry(authorized=("alice",))
    digest = approval_request_digest({"action": "external"})
    with pytest.raises(PermissionError):
        issue(reg, digest, approver="mallory")
    record = issue(reg, digest)
    with pytest.raises(PermissionError):
        reg.revoke(
            record["approval_id"], revoked_by="mallory", reason="unauthorized",
        )


def test_tampered_record_signature_fails_closed():
    reg = registry()
    digest = approval_request_digest({"action": "external"})
    record = issue(reg, digest)
    reg._records[record["approval_id"]] = replace(
        reg._records[record["approval_id"]], reason="Tampered approval reason",
    )
    result = reg.consume(record["approval_id"], request_digest=digest)
    assert result["decision"] == "APPROVAL_SIGNATURE_INVALID"


def test_registry_rejects_weak_key_bad_digest_and_expiry():
    with pytest.raises(ValueError, match="32 bytes"):
        ApprovalRegistry(signing_key=b"weak", authorize_approver=lambda actor, digest: True)
    reg = registry()
    with pytest.raises(ValueError, match="SHA-256"):
        issue(reg, "not-a-digest")
    digest = approval_request_digest({"action": "external"})
    with pytest.raises(ValueError, match="later"):
        issue(reg, digest, expires_at=100)


def make_engine(*, now=100.0):
    reg = registry(now=now)
    calls = []
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda context: calls.append(context["question"]) or {"ok": True}},
        total_budget=10,
        approval_registry=reg,
    )
    engine.create_session("approval-session", ["Question"])
    engine.sessions["approval-session"].queue[0]["requires_external_effect"] = True
    engine.sessions["approval-session"].queue[0]["cost_estimates"] = {"EXPLORE": 1}
    return engine, reg, calls


def test_orchestrator_consumes_exact_approval_record_for_consequential_action():
    engine, reg, calls = make_engine()
    envelope = engine.build_approval_envelope(
        "approval-session", "Question", "EXPLORE", 1,
        metadata={"requires_external_effect": True}, occurrence=1,
    )
    record = issue(reg, envelope["request_digest"])
    result = engine.run(
        "approval-session",
        max_cycles=1,
        approval_record_ids={envelope["request_id"]: record["approval_id"]},
    )
    assert calls == ["Question"]
    executed = next(event for event in engine.sessions["approval-session"].events
                    if event["event_type"] == "ACTION_EXECUTED")
    assert executed["payload"]["approval_receipt"]["mode"] == "SIGNED_SINGLE_USE_RECORD"
    assert executed["payload"]["approval_receipt"]["approval_id"] == record["approval_id"]
    assert reg.record_snapshot(record["approval_id"])["status"] == "CONSUMED"
    assert result["audit_valid"]


def test_registry_mode_rejects_legacy_bare_approval_id():
    engine, _reg, calls = make_engine()
    request_id = engine.approval_id("approval-session", "Question", "EXPLORE")
    result = engine.run(
        "approval-session", max_cycles=1, approvals={request_id},
    )
    assert calls == []
    assert any(event["event_type"] == "ACTION_BLOCKED"
               and event["payload"]["decision"] == "APPROVAL_REQUIRED"
               for event in engine.sessions["approval-session"].events)
    assert result["audit_valid"]


def test_orchestrator_rejects_approval_bound_to_different_cost():
    engine, reg, calls = make_engine()
    envelope = engine.build_approval_envelope(
        "approval-session", "Question", "EXPLORE", 2,
        metadata={"requires_external_effect": True}, occurrence=1,
    )
    record = issue(reg, envelope["request_digest"])
    engine.run(
        "approval-session", max_cycles=1,
        approval_record_ids={envelope["request_id"]: record["approval_id"]},
    )
    assert calls == []
    assert any(event["event_type"] == "APPROVAL_RECORD_REJECTED"
               and event["payload"]["decision"] == "APPROVAL_REQUEST_MISMATCH"
               for event in engine.sessions["approval-session"].events)


def test_approval_digest_binds_adapter_identity():
    engine, reg, calls = make_engine()
    envelope = engine.build_approval_envelope(
        "approval-session", "Question", "EXPLORE", 1,
        metadata={"requires_external_effect": True}, occurrence=1,
    )
    record = issue(reg, envelope["request_digest"])
    engine.adapters["EXPLORE"] = lambda _: calls.append("changed") or {"ok": True}
    engine.run(
        "approval-session", max_cycles=1,
        approval_record_ids={envelope["request_id"]: record["approval_id"]},
    )
    assert calls == []
    assert any(event["event_type"] == "APPROVAL_RECORD_REJECTED"
               for event in engine.sessions["approval-session"].events)


def test_planner_mandated_approval_uses_structured_record():
    reg = registry()
    calls = []
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: calls.append("called") or {"ok": True}},
        total_budget=10, approval_registry=reg,
    )
    engine.create_session("planner-approval", ["Question"])
    candidate = ResearchCandidate(
        candidate_id="candidate-1", question_id="q-1", action="EXPLORE",
        information_gain=0.9, uncertainty_reduction=0.9,
        feasibility=0.9, risk=0.1, estimated_cost=1,
        requires_approval=True,
    )
    envelope = engine.build_approval_envelope(
        "planner-approval", "Question", "EXPLORE", 1,
        requires_approval=True, occurrence=1, question_id="q-1",
        origin="EVIDENCE_AWARE_PLANNER",
    )
    record = issue(reg, envelope["request_digest"])
    result = engine.run_planned_actions(
        "planner-approval", "q-1", "Question", [candidate],
        approval_record_ids={envelope["request_id"]: record["approval_id"]},
    )
    assert calls == ["called"]
    assert result["executed"][0]["status"] == "EXECUTED"
    assert reg.record_snapshot(record["approval_id"])["status"] == "CONSUMED"


def test_build_approval_envelope_rejects_malformed_metadata():
    engine, _, _ = make_engine()
    with pytest.raises(ValueError, match="metadata"):
        engine.build_approval_envelope(
            "approval-session", "Question", "EXPLORE", 1, metadata=[],
        )

def test_approval_is_not_consumed_when_resource_policy_denies_request():
    from imia.open_research_policy import OpenResearchPolicy

    reg = registry()
    calls = []
    engine = OpenEndedResearchOrchestrator(
        {"EXPLORE": lambda _: calls.append("called") or {"ok": True}},
        total_budget=10,
        policy=OpenResearchPolicy(max_estimated_cost=0.5),
        approval_registry=reg,
    )
    engine.create_session("resource-denied", ["Q"])
    engine.sessions["resource-denied"].queue[0]["requires_external_effect"] = True
    engine.sessions["resource-denied"].queue[0]["cost_estimates"] = {"EXPLORE": 1}
    envelope = engine.build_approval_envelope(
        "resource-denied", "Q", "EXPLORE", 1,
        metadata={"requires_external_effect": True}, occurrence=1,
    )
    record = issue(reg, envelope["request_digest"])
    engine.run(
        "resource-denied", max_cycles=1,
        approval_record_ids={envelope["request_id"]: record["approval_id"]},
    )
    assert calls == []
    assert reg.record_snapshot(record["approval_id"])["status"] == "ISSUED"
    assert any(event["event_type"] == "ACTION_BLOCKED"
               and event["payload"]["decision"] == "RESOURCE_LIMIT"
               for event in engine.sessions["resource-denied"].events)


def test_approval_digest_binds_additional_action_payload():
    engine, reg, calls = make_engine()
    envelope = engine.build_approval_envelope(
        "approval-session", "Question", "EXPLORE", 1,
        metadata={"requires_external_effect": True}, occurrence=1,
        action_payload={"source_scope": "public"},
    )
    record = issue(reg, envelope["request_digest"])
    engine.sessions["approval-session"].queue[0]["source_scope"] = "private"
    engine.run(
        "approval-session", max_cycles=1,
        approval_record_ids={envelope["request_id"]: record["approval_id"]},
    )
    assert calls == []
    assert any(event["event_type"] == "APPROVAL_RECORD_REJECTED"
               and event["payload"]["decision"] == "APPROVAL_REQUEST_MISMATCH"
               for event in engine.sessions["approval-session"].events)



def test_concurrent_consumption_is_atomic_and_single_use():
    from concurrent.futures import ThreadPoolExecutor

    reg = registry()
    digest = approval_request_digest({"action": "external"})
    record = issue(reg, digest)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(
            lambda _: reg.consume(record["approval_id"], request_digest=digest),
            range(8),
        ))
    assert sum(result["allowed"] for result in results) == 1
    assert sum(result["decision"] == "APPROVAL_ALREADY_CONSUMED"
               for result in results) == 7
    assert reg.audit_is_valid()


def test_run_forwards_signed_approval_records_to_internal_experiment(monkeypatch):
    actions = {
        "EXPLORE", "GENERATE_HYPOTHESIS", "FORM_COMPETING_THEORIES",
        "DESIGN_EXPERIMENT", "RUN_INTERNAL_EXPERIMENT",
    }
    engine = OpenEndedResearchOrchestrator(
        {action: (lambda _context: {}) for action in actions},
        total_budget=10,
    )
    engine.create_session("internal-experiment-forwarding", ["Question"])
    observed = []

    def fake_invoke(session, action, context, approvals, approval_record_ids=None):
        observed.append((action, approval_record_ids))
        return {"executed": True, "status": "EXECUTED", "action": action, "output": {}}

    monkeypatch.setattr(engine, "_invoke", fake_invoke)
    records = {"request-for-internal-experiment": "signed-record-123"}
    engine.run(
        "internal-experiment-forwarding",
        max_cycles=1,
        approval_record_ids=records,
    )
    internal = [entry for entry in observed if entry[0] == "RUN_INTERNAL_EXPERIMENT"]
    assert len(internal) == 1
    assert internal[0][1] == records
