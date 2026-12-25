"""W8.21 tests for host authorization at the recovered task start boundary."""

import pytest

from imia.open_ended_research_orchestrator import ResearchSession
from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec
from imia.research_session_recovery import RecoveredResearchSession


def _reserved_recovered_bundle():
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

    scheduler = AdaptiveResearchScheduler.from_snapshot(
        original.snapshot(), mark_interrupted=True,
    )
    scheduler.recover_interrupted(
        "resume-start", actual_cost=0.2, reason="host reconciled prior attempt",
    )
    scheduler.schedule(available_budget=2.0)
    session = ResearchSession(
        session_id="start-boundary",
        seed_questions=["question"],
        state="PAUSED",
    )
    return RecoveredResearchSession(
        session_id="start-boundary",
        session=session,
        scheduler=scheduler,
        learning_ledger=None,
        approval_registry=None,
    )


def test_reserved_task_start_requires_policy_and_approval_without_mutation():
    bundle = _reserved_recovered_bundle()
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


def test_reserved_task_start_is_separately_authorized_and_does_not_dispatch_adapter():
    bundle = _reserved_recovered_bundle()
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


def test_reserved_task_start_rejects_unreserved_or_interrupted_task():
    bundle = _reserved_recovered_bundle()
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
    policy_state, requires_authorization,
):
    from dataclasses import replace

    bundle = _reserved_recovered_bundle()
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
