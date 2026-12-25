"""W8.20 regression tests for fail-closed interrupted-task resume inputs."""

import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_event_store import ResearchEventStore
from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec
from imia.research_session_recovery import ResearchSessionRecovery


def _restored_bundle(tmp_path):
    database = tmp_path / "resume-input-validation.sqlite3"
    store = ResearchEventStore(database)
    engine = OpenEndedResearchOrchestrator({}, event_store=store)
    engine.create_session("resume-input-validation", ["question"])
    scheduler = AdaptiveResearchScheduler()
    scheduler.submit_many([
        ResearchTaskSpec(
            task_id="interrupted",
            question_id="question",
            priority=0.9,
            estimated_cost=1.0,
            max_attempts=2,
        )
    ])
    scheduler.schedule(available_budget=2.0)
    scheduler.start("interrupted")
    recovery = ResearchSessionRecovery(store)
    recovery.checkpoint(engine, "resume-input-validation", scheduler=scheduler)

    restored_store = ResearchEventStore(database)
    restored_engine = OpenEndedResearchOrchestrator({}, event_store=restored_store)
    result = ResearchSessionRecovery(restored_store).restore(
        restored_engine, "resume-input-validation",
    )
    return result["recovery_bundle"]


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("actual_cost", -0.1, "actual_cost"),
        ("actual_cost", float("nan"), "actual_cost"),
        ("actual_cost", True, "actual_cost"),
        ("available_budget", -0.1, "available_budget"),
        ("available_budget", float("inf"), "available_budget"),
        ("available_budget", False, "available_budget"),
        ("reason", "", "reason"),
        ("reason", None, "reason"),
    ],
)
def test_invalid_resume_inputs_fail_before_host_authorization_or_mutation(
    tmp_path, field, value, message,
):
    bundle = _restored_bundle(tmp_path)
    before = bundle.scheduler.snapshot()
    callbacks = []

    arguments = {
        "actual_cost": 0.25,
        "reason": "host confirmed retry is safe",
        "available_budget": 2.0,
        "policy_authorizer": lambda context: callbacks.append("policy") or True,
        "approval_validator": lambda context: callbacks.append("approval") or True,
    }
    arguments[field] = value

    with pytest.raises(ValueError, match=message):
        bundle.authorize_interrupted_task_resume("interrupted", **arguments)

    assert callbacks == []
    assert bundle.scheduler.snapshot() == before
    assert bundle.scheduler.tasks["interrupted"].recovery_required is True
    assert bundle.scheduler.audit_is_valid()
