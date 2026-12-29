"""Tests for the Module 14.16 to UARE cryptographic receipt adapter."""
import hashlib
import sqlite3

import pytest

from imia.approval_receipt_assurance import (
    ApprovalReceiptVerification,
    verify_durable_approval_receipt,
)
from imia.assurance_contract import create_envelope
from imia.durable_approval_guard import DurableApprovalConsumptionGuard
from imia.evidence_resolver import EvidenceResolutionReport
from imia.universal_assurance_report import build_assurance_report


def _digest():
    return hashlib.sha256(b"request").hexdigest()


def test_authenticated_receipt_is_verified_by_host_configured_guard(tmp_path):
    key = b"k" * 32
    guard = DurableApprovalConsumptionGuard(
        tmp_path / "receipts.db", receipt_signing_key=key, receipt_key_id="host-key-7"
    )
    guard.consume("approval-1", request_digest=_digest(), consumer_id="worker-1", consumed_at=1.0)

    result = verify_durable_approval_receipt(guard, "approval-1")

    assert result.status == "AUTHENTICATED"
    assert result.receipt["approval_id"] == "approval-1"
    assert "key" not in result.__dict__


def test_wrong_host_key_fails_closed(tmp_path):
    database = tmp_path / "receipts.db"
    writer = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=b"a" * 32, receipt_key_id="key-a"
    )
    writer.consume("approval-2", request_digest=_digest(), consumer_id="worker", consumed_at=2.0)
    reader = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=b"b" * 32, receipt_key_id="key-a"
    )

    result = verify_durable_approval_receipt(reader, "approval-2")

    assert result.status == "VERIFICATION_FAILED"
    assert result.receipt is None


def test_malformed_receipt_fields_fail_closed(tmp_path):
    database = tmp_path / "receipts.db"
    guard = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=b"k" * 32, receipt_key_id="key-a"
    )
    guard.consume(
        "approval-malformed", request_digest=_digest(),
        consumer_id="worker", consumed_at=2.0,
    )
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE consumed_approvals SET consumed_at = ? WHERE approval_id = ?",
            ("not-a-number", "approval-malformed"),
        )

    result = verify_durable_approval_receipt(guard, "approval-malformed")

    assert result.status == "VERIFICATION_FAILED"
    assert result.receipt is None


def test_wrong_key_id_fails_closed(tmp_path):
    database = tmp_path / "receipts.db"
    writer = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=b"a" * 32, receipt_key_id="key-a"
    )
    writer.consume("approval-3", request_digest=_digest(), consumer_id="worker", consumed_at=3.0)
    reader = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=b"a" * 32, receipt_key_id="key-b"
    )

    assert verify_durable_approval_receipt(reader, "approval-3").status == "VERIFICATION_FAILED"


def test_legacy_receipt_is_not_misreported_as_authenticated(tmp_path):
    database = tmp_path / "receipts.db"
    legacy = DurableApprovalConsumptionGuard(database)
    legacy.consume("approval-4", request_digest=_digest(), consumer_id="worker", consumed_at=4.0)

    result = verify_durable_approval_receipt(legacy, "approval-4")

    assert result.status == "UNAUTHENTICATED"
    assert result.receipt["approval_id"] == "approval-4"


def test_verified_absence_is_distinct_from_storage_verification_failure(tmp_path):
    guard = DurableApprovalConsumptionGuard(
        tmp_path / "receipts.db", receipt_signing_key=b"k" * 32
    )

    result = verify_durable_approval_receipt(guard, "not-there")

    assert result.status == "NOT_PRESENT"
    assert result.receipt is None


def test_uare_uses_adapter_result_not_caller_asserted_authentication(tmp_path):
    guard = DurableApprovalConsumptionGuard(
        tmp_path / "receipts.db", receipt_signing_key=b"k" * 32
    )
    guard.consume("approval-5", request_digest=_digest(), consumer_id="worker", consumed_at=5.0)
    verification = verify_durable_approval_receipt(guard, "approval-5")
    envelope = create_envelope(
        envelope_id="env", module_id="test", contract_version="1",
        input_payload={}, output_payload={}, evidence_refs=("ev",),
    )
    evidence = EvidenceResolutionReport(str(tmp_path), ())
    report = build_assurance_report(
        envelope, evidence, approval_receipt_status="INVALID",
        approval_receipt_verification=verification,
    )

    assert report.approval_receipt_status == "AUTHENTICATED"
    assert report.approval_receipt_id == "approval-5"
    assert report.authorization_granted is False
    assert report.claims_promoted is False


def test_uare_labels_adapter_verification_as_verified_not_caller_assertion(tmp_path):
    guard = DurableApprovalConsumptionGuard(
        tmp_path / "receipts.db", receipt_signing_key=b"k" * 32
    )
    guard.consume("approval-6", request_digest=_digest(), consumer_id="worker", consumed_at=6.0)
    verification = verify_durable_approval_receipt(guard, "approval-6")
    envelope = create_envelope(
        envelope_id="env-6", module_id="test", contract_version="1",
        input_payload={}, output_payload={},
    )
    report = build_assurance_report(
        envelope, EvidenceResolutionReport(str(tmp_path), ()),
        approval_receipt_verification=verification,
    )

    codes = {issue.code for issue in report.issues}
    assert "APPROVAL_RECEIPT_AUTHENTICATED" in codes
    assert "APPROVAL_AUTHENTICATION_ASSERTED" not in codes


def test_fabricated_authenticated_result_is_rejected(tmp_path):
    envelope = create_envelope(
        envelope_id="env-forged", module_id="test", contract_version="1",
        input_payload={}, output_payload={},
    )
    forged = ApprovalReceiptVerification(
        approval_id="invented", status="AUTHENTICATED",
        detail="caller-created object",
    )

    with pytest.raises(ValueError, match="must be produced by verify_durable_approval_receipt"):
        build_assurance_report(
            envelope, EvidenceResolutionReport(str(tmp_path), ()),
            approval_receipt_verification=forged,
        )


def test_uare_records_adapter_verified_failure_as_error(tmp_path):
    database = tmp_path / "receipts.db"
    writer = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=b"a" * 32, receipt_key_id="key-a"
    )
    writer.consume("approval-fail", request_digest=_digest(), consumer_id="worker", consumed_at=7.0)
    reader = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=b"b" * 32, receipt_key_id="key-a"
    )
    verification = verify_durable_approval_receipt(reader, "approval-fail")
    envelope = create_envelope(
        envelope_id="env-fail", module_id="test", contract_version="1",
        input_payload={}, output_payload={},
    )

    report = build_assurance_report(
        envelope, EvidenceResolutionReport(str(tmp_path), ()),
        approval_receipt_verification=verification,
    )

    assert report.approval_receipt_status == "VERIFICATION_FAILED"
    issue = next(item for item in report.issues if item.code == "APPROVAL_RECEIPT_NOT_AUTHENTICATED")
    assert issue.severity == "ERROR"



def test_authenticated_result_exposes_immutable_guard_outcome(tmp_path):
    guard = DurableApprovalConsumptionGuard(
        tmp_path / "receipts.db", receipt_signing_key=b"k" * 32,
        receipt_key_id="host-key-immutable",
    )
    guard.consume(
        "approval-immutable", request_digest=_digest(),
        consumer_id="worker", consumed_at=8.0,
    )

    result = verify_durable_approval_receipt(guard, "approval-immutable")

    assert result.status == "AUTHENTICATED"
    assert "HMAC-SHA256" in result.detail
    assert "host-key-immutable" in result.detail
    with pytest.raises(TypeError):
        result.receipt["consumer_id"] = "tampered"


def test_guard_verification_outcome_is_explicit_and_immutable(tmp_path):
    guard = DurableApprovalConsumptionGuard(
        tmp_path / "receipts.db", receipt_signing_key=b"k" * 32,
        receipt_key_id="host-key-outcome",
    )
    guard.consume(
        "approval-outcome", request_digest=_digest(),
        consumer_id="worker", consumed_at=9.0,
    )

    outcome = guard.verify_lookup("approval-outcome")

    assert outcome.status == "AUTHENTICATED"
    assert outcome.verification_method == "HMAC-SHA256"
    assert outcome.receipt_version == 1
    assert outcome.key_id == "host-key-outcome"
    with pytest.raises(TypeError):
        outcome.receipt["consumer_id"] = "tampered"


def test_independent_guard_instance_reproduces_authenticated_result(tmp_path):
    database = tmp_path / "shared-receipts.db"
    writer = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=b"r" * 32, receipt_key_id="repro-key",
    )
    writer.consume(
        "approval-reproduced", request_digest=_digest(),
        consumer_id="worker", consumed_at=10.0,
    )
    independent_reader = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=b"r" * 32, receipt_key_id="repro-key",
    )

    result = verify_durable_approval_receipt(independent_reader, "approval-reproduced")

    assert result.status == "AUTHENTICATED"
    assert result.receipt["approval_id"] == "approval-reproduced"
    assert "HMAC-SHA256" in result.detail
