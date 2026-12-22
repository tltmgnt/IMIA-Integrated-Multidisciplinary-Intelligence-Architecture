"""Synthetic tests for Milestone 217 adaptive research feedback."""
import pytest

from imia.six_problem_research_prioritization_216 import (
    ResearchTask, build_research_allocation_plan,
)
from imia.adaptive_research_feedback_controller_217 import (
    ResearchObservation, build_adaptive_feedback_report,
    validate_adaptive_feedback_report,
)

def make_plan():
    tasks = (
        ResearchTask("task-a", "riemann_hypothesis", "COMPUTATION", "Explore candidate",
                     (), .8, .7, .9, .6, .8, (("cpu", 2),)),
        ResearchTask("task-b", "p_vs_np", "FORMALIZATION", "Formalize lemma",
                     (), .7, .6, .8, .7, .9, (("cpu", 1),)),
    )
    return build_research_allocation_plan(tasks, resource_capacity=(("cpu", 5),))

def obs(task="task-a", oid="o1", expected=.8, actual=.2, blocker=False):
    return ResearchObservation(task, oid, "commit:abc123", "evidence://record/1",
                               "2026-12-22T10:00:00Z", expected, actual,
                               4, 5, blocker)

def test_yield_delta_and_efficiency_are_reported():
    report = build_adaptive_feedback_report(make_plan(), (obs(),))
    item = report.feedback[0]
    assert item.evidence_yield_delta == pytest.approx(-.6)
    assert item.resource_efficiency == pytest.approx(.8)
    assert item.priority_adjustment == pytest.approx(-6)

def test_stall_detected_after_consecutive_low_yield():
    history = (obs(oid="old"),)
    report = build_adaptive_feedback_report(make_plan(), (obs(oid="new"),), history=history)
    item = report.feedback[0]
    assert item.low_yield_streak == 2
    assert item.stalled is True
    assert item.recommendation == "PAUSE_AND_REASSESS_METHOD"
    assert item.priority_adjustment == -10

def test_recovery_resets_low_yield_streak():
    history = (obs(oid="old"),)
    report = build_adaptive_feedback_report(
        make_plan(), (obs(oid="new", actual=.9, blocker=True),), history=history)
    assert report.feedback[0].low_yield_streak == 0
    assert report.feedback[0].stalled is False

def test_unobserved_tasks_are_explicit():
    report = build_adaptive_feedback_report(make_plan(), (obs(),))
    assert report.unobserved_task_ids == ("task-b",)

def test_unknown_task_rejected():
    with pytest.raises(ValueError, match="unknown task_id"):
        build_adaptive_feedback_report(make_plan(), (obs(task="missing"),))

def test_duplicate_observation_id_rejected_across_history():
    with pytest.raises(ValueError, match="duplicate observation_id"):
        build_adaptive_feedback_report(make_plan(), (obs(),), history=(obs(),))

def test_duplicate_current_task_rejected():
    with pytest.raises(ValueError, match="one current observation"):
        build_adaptive_feedback_report(make_plan(), (obs(), obs(oid="o2")))

def test_non_finite_measurement_rejected():
    with pytest.raises(ValueError, match="finite"):
        build_adaptive_feedback_report(make_plan(), (obs(actual=float("nan")),))

def test_evidence_reference_and_revision_required():
    row = obs()
    row = ResearchObservation(**{**row.__dict__, "evidence_reference": ""})
    with pytest.raises(ValueError, match="evidence_reference"):
        build_adaptive_feedback_report(make_plan(), (row,))

def test_adjustments_are_bounded_and_report_integrity_validates():
    report = build_adaptive_feedback_report(make_plan(), (obs(),))
    assert validate_adaptive_feedback_report(report)
    assert all(abs(x.priority_adjustment) <= 10 for x in report.feedback)

def test_proof_state_never_advances():
    report = build_adaptive_feedback_report(make_plan(), (obs(actual=1.0),))
    assert report.proof_validity == "NOT_VERIFIED"
    assert report.theorem_resolution == "NOT_ASSESSED"
    assert report.claim_state_mutated is False

def test_digest_tampering_detected():
    from dataclasses import replace
    report = build_adaptive_feedback_report(make_plan(), (obs(),))
    altered = replace(report, unobserved_task_ids=())
    with pytest.raises(ValueError, match="digest mismatch"):
        validate_adaptive_feedback_report(altered)

def test_invalid_threshold_rejected():
    with pytest.raises(ValueError, match="low_yield_ratio"):
        build_adaptive_feedback_report(make_plan(), (), low_yield_ratio=1.5)
