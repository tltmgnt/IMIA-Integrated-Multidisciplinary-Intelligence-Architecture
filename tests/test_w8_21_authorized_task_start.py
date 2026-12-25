"""W8.21 tests for host authorization at the recovered task start boundary."""

import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_event_store import ResearchEventStore
from imia.research_session_recovery import ResearchSessionRecovery
from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec


def _reserved_recovered_bundle(tmp_path):
    database = tmp_path / "authorized-start.sqlite3"
    store = ResearchEventStore(database)
    first = OpenEndedResearchOrchestrator({}, event_store=store)
    first.create_session("start-boundary", ["question"])
    original = AdaptiveResearchScheduler()
    original.submit_many([
        ResearchTaskSpec(
            task_id="resume-start",
            question_id="question",
            priority=0.9,
            estimated_cost=1.0,
            max_attempts=2,
        )
    ])
    original.schedule(available_budget=2.0)
    original.start("resume-start")
    ResearchSessionRecovery(store).checkpoint(
        first, "start-boundary", scheduler=original,
    )

    second = OpenEndedResearchOrchestrator(
        {}, event_store=ResearchEventStore(database),
    )
    restored = ResearchSessionRecovery(second.event_store).restore(
        second, "start-boundary",
    )
    bundle = restored["recovery_bundle"]
    bundle.authorize_interrupted_task_resume(
        "resume-start",
        actual_cost=0.2,
        reason="host reconciled prior attempt",
        available_budget=2.0,
        policy_authorizer=lambda context: True,
        approval_validator=lambda context: True,
    )
    return bundle

def test_reserved_task_start_requires_policy_and_approval_without_mutation(tmp_path):
    bundle = _reserved_recovered_bundle(tmp_path)
    before = bundle.scheduler.snapshot()

    with pytest.raises(PermissionError, match="policy authorization denied"):
        bundle.authorize_reserved_task_start(
            "resume-start",
            policy_authorizer=lambda context: False,
            approval_validator=lambda context: True,
        )
    assert bundle.scheduler.snapshot() == before

    with pytest.raises(PermissionError, match="approval validation denied"):
        bundle.authorize_reserved_task_start(
            "resume-start",
            policy_authorizer=lambda context: True,
            approval_validator=lambda context: False,
        )
    assert bundle.scheduler.snapshot() == before
    assert bundle.scheduler.tasks["resume-start"].status == "SCHEDULED"


def test_reserved_task_start_is_separately_authorized_and_does_not_dispatch_adapter(tmp_path):
    bundle = _reserved_recovered_bundle(tmp_path)
    seen = []

    result = bundle.authorize_reserved_task_start(
        "resume-start",
        policy_authorizer=lambda context: seen.append(("policy", context)) or True,
        approval_validator=lambda context: seen.append(("approval", context)) or True,
    )

    assert [item[0] for item in seen] == ["policy", "approval"]
    assert result["authorized"] is True
    assert result["policy_authorized"] is True
    assert result["approval_validated"] is True
    assert result["task_started"] is True
    assert result["task"]["status"] == "RUNNING"
    assert result["adapter_dispatched"] is False
    assert result["external_effect_started"] is False
    assert bundle.scheduler.audit_is_valid()


def test_reserved_task_start_rejects_unreserved_or_interrupted_task(tmp_path):
    bundle = _reserved_recovered_bundle(tmp_path)
    bundle.scheduler.recover_interrupted(
        "resume-start", actual_cost=0.0, reason="test re-interruption",
    )

    with pytest.raises(ValueError, match="explicitly recovered and reserved"):
        bundle.authorize_reserved_task_start(
            "resume-start",
            policy_authorizer=lambda context: True,
            approval_validator=lambda context: True,
        )


@pytest.mark.parametrize(
    ("policy_state", "requires_authorization"),
    [
        ("ACTIVE", True),
        ("RECOVERED_INERT", False),
    ],
)
def test_reserved_task_start_requires_inert_recovery_bundle(
    policy_state, requires_authorization, tmp_path,
):
    from dataclasses import replace

    bundle = _reserved_recovered_bundle(tmp_path)
    invalid_bundle = replace(
        bundle,
        policy_state=policy_state,
        requires_explicit_authorization=requires_authorization,
    )
    before = invalid_bundle.scheduler.snapshot()
    calls = []

    with pytest.raises(ValueError, match="not awaiting explicit recovery authorization"):
        invalid_bundle.authorize_reserved_task_start(
            "resume-start",
            policy_authorizer=lambda context: calls.append("policy") or True,
            approval_validator=lambda context: calls.append("approval") or True,
        )

    assert calls == []
    assert invalid_bundle.scheduler.snapshot() == before
