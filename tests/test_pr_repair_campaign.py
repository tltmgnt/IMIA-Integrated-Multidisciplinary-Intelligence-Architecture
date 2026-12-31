import pytest

from imia.pr_repair_campaign import (
    TARGETS,
    CampaignPolicyError,
    CheckObservation,
    PRObservation,
    PRRepairCampaignAgent,
    decide_pr,
    diagnose_failure,
    validate_observation,
)

REPO = "tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture"
SHA = "a" * 40
MERGE = "b" * 40


def observation(number=1191, **changes):
    values = {"repository": REPO, "number": number, "state": "open", "head_sha": SHA,
              "base_sha": MERGE, "checks": (), "required_checks": ("unit",)}
    values.update(changes)
    return PRObservation(**values)


def check(name="unit", **changes):
    values = {"name": name, "head_sha": SHA, "status": "completed", "conclusion": "success",
              "run_id": "run-1", "job_id": "job-1", "log_digest": "c" * 64}
    values.update(changes)
    return CheckObservation(**values)


def test_campaign_scope_is_exact_and_ordered():
    assert tuple(item.number for item in TARGETS) == tuple(range(1191, 1202))
    with pytest.raises(CampaignPolicyError, match="exactly"):
        PRRepairCampaignAgent(REPO, object()).run((1191, 1192))


def test_observation_identity_and_sha_are_validated():
    with pytest.raises(CampaignPolicyError, match="identity"):
        validate_observation(observation(number=1192), REPO, 1191)
    with pytest.raises(CampaignPolicyError, match="SHA"):
        validate_observation(observation(head_sha="stale"), REPO, 1191)


def test_stale_checks_never_count_as_success():
    result = decide_pr(TARGETS[0], observation(checks=(check(head_sha=MERGE),)))
    assert result.decision == "WAIT_FOR_EXACT_HEAD_EVIDENCE"


def test_pending_check_blocks_progress():
    result = decide_pr(TARGETS[0], observation(checks=(check(status="in_progress", conclusion=None),)))
    assert result.decision == "WAIT_FOR_CI"


def test_failed_exact_head_check_requires_log_diagnosis():
    result = decide_pr(TARGETS[0], observation(checks=(check(conclusion="failure", log_digest=None),)))
    assert result.decision == "DIAGNOSE_FAILURES"
    assert any("Missing log digest" in item for item in result.evidence_gaps)


def test_merged_pr_without_exact_head_checks_is_not_verified():
    result = decide_pr(TARGETS[0], observation(state="closed", merged_at="2026-12-30T00:00:00Z",
                                               merge_sha=MERGE))
    assert result.decision == "MERGED_EVIDENCE_GAP"


def test_merged_pr_requires_independent_review():
    result = decide_pr(TARGETS[0], observation(state="closed", merged_at="2026-12-30T00:00:00Z",
                                               merge_sha=MERGE, checks=(check(),)))
    assert result.decision == "MERGED_REVIEW_GAP"


def test_merged_pr_is_verified_only_with_exact_checks_and_independent_review():
    result = decide_pr(TARGETS[0], observation(state="closed", merged_at="2026-12-30T00:00:00Z",
                                               merge_sha=MERGE, checks=(check(),),
                                               independent_review="PASS"))
    assert result.decision == "VERIFIED_MERGED"
    assert result.accepted_claims == ("software-repair checks",)


def test_superseded_open_pr_never_gets_merge_recommendation():
    result = decide_pr(TARGETS[2], observation(number=1193))
    assert result.decision == "SUPERSEDED_OPEN"
    assert "never merge" in " ".join(result.required_actions).lower()


def test_closed_unmerged_draft_is_not_reopened_or_accepted():
    result = decide_pr(TARGETS[3], observation(number=1194, state="closed", draft=True))
    assert result.decision == "SUPERSEDED_CLOSED"


def test_completed_check_with_unknown_conclusion_fails_closed():
    with pytest.raises(CampaignPolicyError, match="conclusion"):
        validate_observation(observation(checks=(check(conclusion="maybe"),)), REPO, 1191)


def test_duplicate_check_names_from_distinct_jobs_are_valid():
    validate_observation(observation(checks=(
        check(job_id="job-a"), check(job_id="job-b")
    )), REPO, 1191)


class FakeObserver:
    def __init__(self, values):
        self.values = values

    def observe(self, repository, pr_number):
        return self.values[pr_number]


def test_campaign_report_is_deterministic_and_hash_bound():
    values = {
        n: observation(number=n, state="closed", merged_at="2026-12-30T00:00:00Z",
                       merge_sha=MERGE, checks=(check(),), independent_review="PASS")
        for n in range(1191, 1202)
    }
    report = PRRepairCampaignAgent(REPO, FakeObserver(values)).run()
    assert report.verified_merged_count == 11
    assert len(report.report_sha256) == 64
    assert report.report_sha256 == PRRepairCampaignAgent(REPO, FakeObserver(values)).run().report_sha256


@pytest.mark.parametrize(
    ("log", "failure_class", "decision"),
    [
        ("ruff check src/module.py\nF401 unused import", "LINT", "DIAGNOSE"),
        ("pytest: AssertionError: expected 2, got 1", "TEST_ASSERTION", "DIAGNOSE"),
        ("ModuleNotFoundError: No module named 'example'", "DEPENDENCY", "DIAGNOSE"),
        ("Temporary failure in name resolution", "EXTERNAL_INFRASTRUCTURE", "DIAGNOSE"),
        ("unrecognized CI output", "UNKNOWN", "ESCALATE"),
        ("", "MISSING_LOG", "BLOCK"),
    ],
)
def test_failure_diagnosis_is_deterministic_and_unknowns_escalate(log, failure_class, decision):
    result = diagnose_failure(log)
    assert result.failure_class == failure_class
    assert result.decision == decision
    if failure_class in {"UNKNOWN", "MISSING_LOG"}:
        assert result.root_cause is None


def test_unknown_required_check_policy_blocks_acceptance():
    result = decide_pr(TARGETS[0], observation(required_checks=(), checks=(check(),)))
    assert result.decision == "WAIT_FOR_REQUIRED_CHECK_POLICY"


def test_repository_name_rejects_url_injection():
    with pytest.raises(CampaignPolicyError, match="owner/name"):
        PRRepairCampaignAgent("owner/repo?redirect=evil", object())
