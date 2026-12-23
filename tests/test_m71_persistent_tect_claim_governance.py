import tempfile

import pytest

from m55_attestation import Run, digest, manifest_id
from m56_reproduction_review import Review
from m71_persistent_tect_claim_governance import (
    GovernanceError, PersistentTECTClaimGovernance,
)


def evidence(label="claim-a"):
    manifest = {
        "claim": label, "scope": "bounded test conditions",
        "input_digest": digest(label.encode()),
        "expected_output_digest": digest(b"expected-output"),
    }
    mid = manifest_id(manifest)
    runs = [
        Run(mid, "verifier-a", "1", "operator-a", "env-a", "PASS", digest(b"expected-output")),
        Run(mid, "verifier-b", "1", "operator-b", "env-b", "PASS", digest(b"expected-output")),
    ]
    review = Review(mid, "independent-reviewer", True, True, "APPROVE")
    return manifest, runs, review


def assurance():
    return {
        "decision": "AUTHORIZED", "review_id": "tect-review-1",
        "evidence_refs": ["dataset-1", "reproduction-1"],
        "independent_review": True, "counterexamples_considered": True,
        "scope": "bounded test conditions",
    }


@pytest.fixture
def governance(tmp_path):
    system = PersistentTECTClaimGovernance(tmp_path / "m71.sqlite")
    manifest, runs, review = evidence()
    system.register_claim("claim-a", manifest)
    yield system, manifest, runs, review
    system.close()


def test_reproduction_candidate_requires_distinct_run_and_review_records(governance):
    system, manifest, runs, review = governance
    result = system.submit_reproduction("claim-a", manifest, runs, review, ["dataset-1"])
    assert result["lifecycle_status"] == "REVIEWED_CANDIDATE"
    assert system.status("claim-a") == "REVIEWED_CANDIDATE"


def test_tect_authorization_only_after_reproduction_candidate(governance):
    system, manifest, runs, review = governance
    blocked = system.authorize("claim-a", assurance())
    assert blocked["decision"] == "BLOCKED"
    system.submit_reproduction("claim-a", manifest, runs, review)
    accepted = system.authorize("claim-a", assurance())
    assert accepted["decision"] == "ACCEPTED_WITHIN_SCOPE"
    assert system.status("claim-a") == "ACCEPTED_WITHIN_SCOPE"


def test_incomplete_tect_record_fails_closed(governance):
    system, manifest, runs, review = governance
    system.submit_reproduction("claim-a", manifest, runs, review)
    result = system.authorize("claim-a", {"decision": "AUTHORIZED"})
    assert result["decision"] == "BLOCKED"
    assert system.status("claim-a") == "BLOCKED"


def test_rejected_claim_retains_reason_and_reviewer(governance):
    system, *_ = governance
    result = system.reject("claim-a", "counterexample invalidates scope", "review-ref-7")
    assert result["decision"] == "REJECTED"
    assert system.status("claim-a") == "REJECTED"
    assert system.history("claim-a")[-1]["payload"]["reason"] == "counterexample invalidates scope"


def test_revocation_propagates_through_dependencies(governance):
    system, manifest, runs, review = governance
    dependent_manifest, dependent_runs, dependent_review = evidence("claim-b")
    system.register_claim("claim-b", dependent_manifest, dependencies=("claim-a",))
    system.submit_reproduction("claim-a", manifest, runs, review)
    system.submit_reproduction("claim-b", dependent_manifest, dependent_runs, dependent_review)
    assert system.status("claim-b") == "REVIEWED_CANDIDATE"
    system.revoke(manifest_id(manifest), "source manifest withdrawn")
    assert system.status("claim-a") == "REVOKED"
    assert system.status("claim-b") == "BLOCKED"


def test_event_history_and_ledger_survive_restart(governance, tmp_path):
    system, manifest, runs, review = governance
    system.submit_reproduction("claim-a", manifest, runs, review)
    system.authorize("claim-a", assurance())
    expected = system.history("claim-a")
    path = system.path
    system.close()
    reopened = PersistentTECTClaimGovernance(path)
    assert reopened.status("claim-a") == "ACCEPTED_WITHIN_SCOPE"
    assert reopened.history("claim-a") == expected
    assert reopened.verify()
    reopened.close()


def test_invalid_claim_and_empty_rejection_reason_are_rejected(governance):
    system, *_ = governance
    with pytest.raises(GovernanceError):
        system.status("unknown")
    with pytest.raises(GovernanceError):
        system.reject("claim-a", "", "reviewer-ref")


def test_later_rejection_supersedes_prior_scoped_acceptance(governance):
    system, manifest, runs, review = governance
    system.submit_reproduction("claim-a", manifest, runs, review)
    system.authorize("claim-a", assurance())
    assert system.status("claim-a") == "ACCEPTED_WITHIN_SCOPE"
    system.reject("claim-a", "new counterexample received", "reviewer-ref-9")
    assert system.status("claim-a") == "REJECTED"


def test_manifest_mismatch_cannot_reach_reviewed_candidate(governance):
    system, manifest, runs, review = governance
    altered = dict(manifest, scope="different scope")
    result = system.submit_reproduction("claim-a", altered, runs, review)
    assert result["lifecycle_status"] == "UNDER_REVIEW"
    assert system.status("claim-a") == "UNDER_REVIEW"
