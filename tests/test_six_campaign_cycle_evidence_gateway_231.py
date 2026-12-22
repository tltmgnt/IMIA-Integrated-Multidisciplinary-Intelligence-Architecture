"""Synthetic tests for IMIA milestone 231."""
from dataclasses import replace
import pytest

from imia.six_campaign_research_cycle_230 import CampaignCycle, SixCampaignResearchCycle, _digest
from imia.six_campaign_cycle_evidence_gateway_231 import (
    create_preregistration, validate_preregistration, submit_execution,
    assess_evidence, adjudicate_evidence, validate_adjudication,
)

PROBLEMS = ("riemann_hypothesis", "p_vs_np", "navier_stokes",
            "yang_mills", "birch_swinnerton_dyer", "hodge_conjecture")


def cycle():
    rows = tuple(CampaignCycle(p, ("candidate-" + str(i),),
        "READY_FOR_PREREGISTRATION", ("ALLOCATION_INTAKE",), ("PREREGISTRATION",),
        (), "Register protocol") for i, p in enumerate(PROBLEMS))
    fields = dict(cycle_id="cycle-test", created_at="2026-12-22T10:00:00Z",
        source_allocation_sha256="a"*64, campaign_cycles=rows, campaign_count=6,
        ready_campaign_ids=PROBLEMS, blocked_campaign_ids=(),
        cycle_status="READY_FOR_SIX_CAMPAIGN_PREREGISTRATION",
        experiment_execution_started=False, evidence_verification_completed=False,
        human_adjudication_completed=False, proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED", claim_state_mutated=False)
    return SixCampaignResearchCycle(**fields, cycle_sha256=_digest(fields))


def prereg():
    return create_preregistration(cycle(), preregistration_id="pre-1",
        campaign_id=PROBLEMS[0], candidate_id="candidate-0",
        hypothesis_version="v1", hypothesis_sha256="b"*64,
        protocol_ref="protocol://1", protocol_sha256="c"*64,
        baseline_definition="baseline-v1", metrics=("metric-1",),
        acceptance_thresholds=("threshold-1",), control_strategy="control-v1",
        registered_at="2026-12-22T10:01:00Z", researcher_ref="researcher-1",
        reviewer_ref="reviewer-1", allocation_approval_ref="approval-1")


def execution():
    return submit_execution(prereg(), execution_id="exec-1",
        started_at="2026-12-22T11:00:00Z", ended_at="2026-12-22T12:00:00Z",
        environment_digest="d"*64, configuration_digest="e"*64,
        resource_consumption_ref="resource://1", raw_result_refs=("artifact://1",),
        deviations=(), errors=(), actor_ref="operator-1")


def test_preregistration_is_bound_to_ready_campaign_and_candidate():
    assert validate_preregistration(prereg())


def test_blocked_campaign_cannot_be_preregistered():
    c = cycle()
    first = replace(c.campaign_cycles[0], campaign_status="BLOCKED")
    rows = (first,) + c.campaign_cycles[1:]
    fields = {k:v for k,v in c.__dict__.items() if k != "cycle_sha256"}
    fields["campaign_cycles"] = rows
    fields["ready_campaign_ids"] = PROBLEMS[1:]
    fields["blocked_campaign_ids"] = (PROBLEMS[0],)
    fields["cycle_status"] = "PARTIALLY_READY"
    bad = SixCampaignResearchCycle(**fields, cycle_sha256=_digest(fields))
    with pytest.raises(ValueError):
        create_preregistration(bad, preregistration_id="x", campaign_id=PROBLEMS[0],
            candidate_id="candidate-0", hypothesis_version="v1", hypothesis_sha256="x",
            protocol_ref="p", protocol_sha256="x", baseline_definition="b",
            metrics=("m",), acceptance_thresholds=("a",), control_strategy="c",
            registered_at="2026-12-22T10:00:00Z", researcher_ref="r",
            reviewer_ref="v", allocation_approval_ref="a")


def test_preregistration_requires_distinct_reviewer():
    with pytest.raises(ValueError):
        create_preregistration(cycle(), preregistration_id="x",
            campaign_id=PROBLEMS[0], candidate_id="candidate-0",
            hypothesis_version="v1", hypothesis_sha256="x", protocol_ref="p",
            protocol_sha256="x", baseline_definition="b", metrics=("m",),
            acceptance_thresholds=("a",), control_strategy="c",
            registered_at="2026-12-22T10:00:00Z", researcher_ref="same",
            reviewer_ref="same", allocation_approval_ref="a")


def test_execution_requires_result_artifact():
    with pytest.raises(ValueError):
        submit_execution(prereg(), execution_id="e", started_at="2026-12-22T11:00:00Z",
            ended_at="2026-12-22T12:00:00Z", environment_digest="d",
            configuration_digest="c", resource_consumption_ref="r",
            raw_result_refs=(), deviations=(), errors=(), actor_ref="a")


def test_execution_time_order_is_enforced():
    with pytest.raises(ValueError):
        submit_execution(prereg(), execution_id="e", started_at="2026-12-22T12:00:00Z",
            ended_at="2026-12-22T11:00:00Z", environment_digest="d",
            configuration_digest="c", resource_consumption_ref="r",
            raw_result_refs=("artifact",), deviations=(), errors=(), actor_ref="a")


def test_structural_validity_does_not_equal_reproduction():
    assessment = assess_evidence(execution(), evidence_state="STRUCTURALLY_VALID",
        evidence_refs=("artifact://1",), structural_checks=("schema-ok",))
    with pytest.raises(ValueError):
        adjudicate_evidence(assessment, decision="SUPPORTED_FOR_LEARNING",
            rationale="Looks structurally sound", reviewer_ref="human-1",
            decided_at="2026-12-22T13:00:00Z")


def test_independent_reproduction_requires_separate_reviewer():
    with pytest.raises(ValueError):
        assess_evidence(execution(), evidence_state="INDEPENDENTLY_REPRODUCED",
            evidence_refs=("artifact://1",), structural_checks=("schema-ok",),
            reproduction_ref="repro://1", independent_reviewer_ref="operator-1")


def test_reproduced_evidence_can_be_human_adjudicated_for_learning():
    assessment = assess_evidence(execution(), evidence_state="INDEPENDENTLY_REPRODUCED",
        evidence_refs=("artifact://1",), structural_checks=("schema-ok",),
        reproduction_ref="repro://1", independent_reviewer_ref="independent-1")
    decision = adjudicate_evidence(assessment, decision="SUPPORTED_FOR_LEARNING",
        rationale="Independent reproduction reviewed; learning record accepted.",
        reviewer_ref="adjudicator-1", decided_at="2026-12-22T13:00:00Z")
    assert decision.approved_learning_record
    assert validate_adjudication(decision)


def test_counterexamples_are_preserved_in_assessment():
    assessment = assess_evidence(execution(), evidence_state="INCONCLUSIVE",
        evidence_refs=("artifact://1",), structural_checks=(),
        counterexample_refs=("counterexample://1",))
    assert assessment.counterexample_refs == ("counterexample://1",)


def test_missing_evidence_cannot_be_supported():
    assessment = assess_evidence(execution(), evidence_state="MISSING",
        evidence_refs=(), structural_checks=())
    with pytest.raises(ValueError):
        adjudicate_evidence(assessment, decision="SUPPORTED_FOR_LEARNING",
            rationale="No evidence", reviewer_ref="reviewer",
            decided_at="2026-12-22T13:00:00Z")


def test_tampered_preregistration_rejected():
    record = prereg()
    with pytest.raises(ValueError):
        validate_preregistration(replace(record, protocol_ref="changed"))


def test_execution_and_assessment_are_distinct_from_proof_acceptance():
    assessment = assess_evidence(execution(), evidence_state="INDEPENDENTLY_REPRODUCED",
        evidence_refs=("artifact://1",), structural_checks=("schema-ok",),
        reproduction_ref="repro://1", independent_reviewer_ref="independent-1")
    decision = adjudicate_evidence(assessment, decision="SUPPORTED_FOR_LEARNING",
        rationale="Reviewed", reviewer_ref="adjudicator-1",
        decided_at="2026-12-22T13:00:00Z")
    assert decision.approved_learning_record
    assert cycle().proof_validity == "NOT_VERIFIED"
    assert cycle().theorem_resolution == "NOT_ASSESSED"
    assert cycle().claim_state_mutated is False
