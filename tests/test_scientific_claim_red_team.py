import pytest

from imia.scientific_claim_red_team import (
    ATTACK_CLASSES, compile_red_team_report, create_red_team_campaign,
    record_challenge_result,
)

H = "a" * 64

def campaign(classes=None):
    return create_red_team_campaign(
        campaign_id="RT-1", claim_id="C-1", claim_statement="For all n, P(n).",
        source_sha256=H, evidence_ids=("proof-1", "audit-1"),
        attack_classes=classes or ATTACK_CLASSES, scope={"domain": "0..20"},
    )

def result(c, outcome="CHALLENGE_PASSED", challenge=None):
    target = c["challenges"][0]
    return record_challenge_result(
        c, challenge_id=challenge or target["challenge_id"], outcome=outcome,
        execution_record={"executor_id": "runner-a", "method_version": "1.0",
                          "completed_at": "2026-12-22T12:00:00Z"},
        evidence_refs=("evidence-1",),
        domain_description="integer n in [0,20]" if outcome == "CLAIM_REFUTED_WITHIN_DOMAIN" else None,
    )

def test_campaign_is_deterministic_and_digest_bound():
    assert campaign() == campaign()
    assert len(campaign()["challenges"]) == len(ATTACK_CLASSES)

def test_rejects_unknown_attack_class():
    with pytest.raises(ValueError, match="unsupported"):
        campaign(("MAGIC",))

def test_requires_claim_and_evidence_identity():
    with pytest.raises(ValueError, match="evidence_id"):
        create_red_team_campaign(campaign_id="x", claim_id="c", claim_statement="P",
            source_sha256=H, evidence_ids=())

def test_each_challenge_has_replayable_input_digest():
    c = campaign()
    for item in c["challenges"]:
        assert len(item["input_sha256"]) == 64
        assert item["expected_target"] == "claim_or_supporting_evidence"

def test_recorded_bounded_counterexample_is_domain_limited():
    c = campaign(("COUNTEREXAMPLE_SEARCH",))
    r = result(c, "CLAIM_REFUTED_WITHIN_DOMAIN")
    assert "only within the declared domain" in r["interpretation"]

def test_executed_result_requires_provenance_and_evidence():
    c = campaign(("ARTIFACT_MUTATION",))
    with pytest.raises(ValueError, match="execution_record"):
        record_challenge_result(c, challenge_id=c["challenges"][0]["challenge_id"],
            outcome="CHALLENGE_PASSED", evidence_refs=("e1",))
    with pytest.raises(ValueError, match="evidence_ref"):
        record_challenge_result(c, challenge_id=c["challenges"][0]["challenge_id"],
            outcome="CHALLENGE_PASSED",
            execution_record={"executor_id":"r","method_version":"1","completed_at":"now"})

def test_not_executed_is_explicit_and_has_no_execution_record():
    c = campaign(("AXIOM_POLICY_CHANGE",))
    r = record_challenge_result(c, challenge_id=c["challenges"][0]["challenge_id"],
                                outcome="NOT_EXECUTED")
    assert r["execution_record"] is None

def test_report_exposes_untested_coverage_and_never_changes_claim():
    c = campaign()
    r = compile_red_team_report(c, [result(c)])
    assert r["executed_count"] == 1
    assert r["coverage_ratio"] < 1
    assert r["claim_state_changed"] is False
    assert r["untested_challenges"]

def test_report_rejects_duplicate_or_tampered_results():
    c = campaign(("COUNTEREXAMPLE_SEARCH",))
    r = result(c)
    with pytest.raises(ValueError, match="duplicate"):
        compile_red_team_report(c, [r, r])
    altered = dict(r, outcome="CHALLENGE_PASSED")
    with pytest.raises(ValueError, match="digest"):
        compile_red_team_report(c, [altered])

def test_report_rejects_result_from_another_campaign():
    c = campaign(("COUNTEREXAMPLE_SEARCH",))
    r = dict(result(c), campaign_id="OTHER")
    with pytest.raises(ValueError, match="different campaign"):
        compile_red_team_report(c, [r])

def test_assumption_and_reproduction_findings_are_adverse_not_automatic_rejection():
    c = campaign(("ASSUMPTION_PERTURBATION",))
    r = record_challenge_result(c, challenge_id=c["challenges"][0]["challenge_id"],
        outcome="ASSUMPTION_SENSITIVE",
        execution_record={"executor_id":"runner","method_version":"1","completed_at":"now"},
        evidence_refs=("e1",))
    report = compile_red_team_report(c, [r])
    assert report["adverse_findings"]
    assert report["claim_state_changed"] is False
    assert report["tectx_recommendation"] == "FURTHER_TESTING"
