"""Tests for the read-only Universal Assurance Report Engine."""
import hashlib

import pytest

from imia.assurance_contract import create_envelope
from imia.evidence_resolver import EvidenceArtifactRef, EvidenceResolution, EvidenceResolutionReport
from imia.universal_assurance_report import (
    VerificationReceipt,
    build_assurance_report,
)


def make_envelope(refs=("ev-1",), status="UNIT_TESTED"):
    return create_envelope(
        envelope_id="env-1", module_id="tga-omega", contract_version="1.0",
        input_payload={"input": 1}, output_payload={"output": 2},
        evidence_refs=refs, validation_status=status,
    )


def resolution(evidence_id="ev-1", status="VERIFIED"):
    digest = hashlib.sha256(b"evidence").hexdigest()
    return EvidenceResolution(
        evidence_id=evidence_id, relative_path="evidence.txt", status=status,
        expected_sha256=digest, actual_sha256=digest if status == "VERIFIED" else None,
        size_bytes=8,
    )


def evidence_report(*items):
    return EvidenceResolutionReport("/repo", tuple(items))


def test_report_joins_envelope_and_verified_evidence_without_authorizing():
    report = build_assurance_report(
        make_envelope(), evidence_report(resolution()),
        supported_versions={"tga-omega": ["1.0"]},
    )
    assert report.contract_compatible is True
    assert report.evidence_integrity_complete is True
    assert report.envelope_digest == make_envelope().digest()
    assert report.human_review_required is True
    assert report.claims_promoted is False
    assert report.authorization_granted is False


def test_missing_and_failed_evidence_are_explicit_issues():
    report = build_assurance_report(
        make_envelope(("missing", "bad")),
        evidence_report(resolution("bad", "DIGEST_MISMATCH")),
    )
    codes = {issue.code for issue in report.issues}
    assert {"EVIDENCE_MISSING", "EVIDENCE_NOT_VERIFIED"} <= codes
    assert report.evidence_integrity_complete is False


def test_duplicate_resolver_ids_are_ambiguous_not_first_match_wins():
    report = build_assurance_report(
        make_envelope(), evidence_report(resolution(), resolution())
    )
    assert report.evidence_results[0]["status"] == "AMBIGUOUS"
    assert any(issue.code == "EVIDENCE_AMBIGUOUS" for issue in report.issues)


def test_unreferenced_resolver_results_are_reported():
    report = build_assurance_report(
        make_envelope(), evidence_report(resolution(), resolution("orphan"))
    )
    assert any(issue.code == "UNREFERENCED_RESOLVER_RESULT" for issue in report.issues)


def test_receipt_assertions_are_labelled_as_unverified_by_report_engine():
    receipt = VerificationReceipt(
        "receipt-1", "unit-test", "UNIT_TESTED", ("ev-1",), "tester", "2026-12-29T00:00:00Z"
    )
    report = build_assurance_report(
        make_envelope(), evidence_report(resolution()), verification_receipts=(receipt,),
        formal_proof_status="VERIFIED",
        independent_reproduction_status="REPRODUCED",
        approval_receipt_status="AUTHENTICATED",
    )
    row = report.verification_receipts[0]
    assert row["assertion_source"] == "caller_supplied_not_independently_authenticated"
    assert any(issue.code == "APPROVAL_AUTHENTICATION_ASSERTED" for issue in report.issues)
    assert report.authorization_granted is False


def test_unknown_statuses_are_rejected():
    with pytest.raises(ValueError, match="formal_proof_status"):
        build_assurance_report(
            make_envelope(), evidence_report(resolution()), formal_proof_status="PROVEN"
        )
    with pytest.raises(ValueError, match="approval_receipt_status"):
        build_assurance_report(
            make_envelope(), evidence_report(resolution()), approval_receipt_status="TRUSTED"
        )


def test_report_digest_is_deterministic_and_changes_with_report_content():
    first = build_assurance_report(make_envelope(), evidence_report(resolution()))
    second = build_assurance_report(make_envelope(), evidence_report(resolution()))
    assert first.digest() == second.digest()
    changed = build_assurance_report(
        make_envelope(status="FAILED"), evidence_report(resolution())
    )
    assert first.digest() != changed.digest()


def test_empty_evidence_references_are_not_misreported_as_complete():
    report = build_assurance_report(make_envelope(()), evidence_report())
    assert report.evidence_integrity_complete is False


def test_contradictory_proof_and_reproduction_states_are_flagged():
    receipt = VerificationReceipt("failed-1", "integration", "FAILED")
    report = build_assurance_report(
        make_envelope(status="FAILED"), evidence_report(resolution()),
        verification_receipts=(receipt,), formal_proof_status="VERIFIED",
        independent_reproduction_status="REPRODUCED",
    )
    assert sum(issue.code == "CONTRADICTORY_VERIFICATION_STATES"
               for issue in report.issues) == 2


def test_duplicate_verification_receipt_ids_are_reported():
    receipt = VerificationReceipt("same", "unit", "UNIT_TESTED")
    report = build_assurance_report(
        make_envelope(), evidence_report(resolution()),
        verification_receipts=(receipt, receipt),
    )
    assert any(issue.code == "DUPLICATE_RECEIPT_ID" for issue in report.issues)


def test_non_string_statuses_are_rejected():
    with pytest.raises(ValueError, match="formal_proof_status"):
        build_assurance_report(
            make_envelope(), evidence_report(resolution()), formal_proof_status=[]
        )
