"""FI-018 regression tests for receipt key rotation and revocation."""

import sqlite3

import pytest

from imia.durable_approval_guard import DurableApprovalConsumptionGuard

DIGEST = "a" * 64
OLD_KEY = b"old receipt verification key material 0001"
NEW_KEY = b"new receipt verification key material 0002"


def test_rotation_accepts_old_receipts_and_signs_new_receipts(tmp_path):
    database = tmp_path / "rotated.sqlite3"
    old_writer = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=OLD_KEY, receipt_key_id="key-old",
    )
    old_writer.consume(
        "approval-old", request_digest=DIGEST,
        consumer_id="worker-old", consumed_at=1.0,
    )

    rotated = DurableApprovalConsumptionGuard(
        database,
        receipt_signing_key=NEW_KEY,
        receipt_key_id="key-new",
        receipt_verification_keys={"key-old": OLD_KEY},
    )
    old_result = rotated.verify_lookup("approval-old")
    assert old_result.status == "AUTHENTICATED"
    assert old_result.key_id == "key-old"

    assert rotated.consume(
        "approval-new", request_digest=DIGEST,
        consumer_id="worker-new", consumed_at=2.0,
    )["allowed"] is True
    new_result = rotated.verify_lookup("approval-new")
    assert new_result.status == "AUTHENTICATED"
    assert new_result.key_id == "key-new"


def test_revoked_receipt_key_is_reported_and_never_downgraded(tmp_path):
    database = tmp_path / "revoked.sqlite3"
    writer = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=OLD_KEY, receipt_key_id="key-old",
    )
    writer.consume(
        "approval-revoked", request_digest=DIGEST,
        consumer_id="worker", consumed_at=3.0,
    )
    reader = DurableApprovalConsumptionGuard(
        database,
        receipt_signing_key=NEW_KEY,
        receipt_key_id="key-new",
        receipt_verification_keys={"key-old": OLD_KEY},
        revoked_receipt_key_ids={"key-old"},
    )

    result = reader.verify_lookup("approval-revoked")
    assert result.status == "REVOKED_KEY"
    assert result.receipt is None
    assert result.key_id == "key-old"


def test_unknown_key_id_fails_closed(tmp_path):
    database = tmp_path / "unknown.sqlite3"
    writer = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=OLD_KEY, receipt_key_id="key-old",
    )
    writer.consume(
        "approval-unknown", request_digest=DIGEST,
        consumer_id="worker", consumed_at=4.0,
    )
    reader = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=NEW_KEY, receipt_key_id="key-new",
    )

    with pytest.raises(sqlite3.DatabaseError, match="key identity"):
        reader.verify_lookup("approval-unknown")


def test_revoked_active_signing_key_is_rejected_at_configuration(tmp_path):
    with pytest.raises(ValueError, match="active signing key cannot be revoked"):
        DurableApprovalConsumptionGuard(
            tmp_path / "invalid.sqlite3",
            receipt_signing_key=NEW_KEY,
            receipt_key_id="key-new",
            revoked_receipt_key_ids={"key-new"},
        )


def test_keyring_rejects_short_or_conflicting_verification_keys(tmp_path):
    with pytest.raises(ValueError, match="at least 32 bytes"):
        DurableApprovalConsumptionGuard(
            tmp_path / "short.sqlite3",
            receipt_signing_key=NEW_KEY,
            receipt_key_id="key-new",
            receipt_verification_keys={"key-old": b"short"},
        )
    with pytest.raises(ValueError, match="conflicts"):
        DurableApprovalConsumptionGuard(
            tmp_path / "conflict.sqlite3",
            receipt_signing_key=NEW_KEY,
            receipt_key_id="key-new",
            receipt_verification_keys={"key-new": OLD_KEY},
        )


def test_verification_only_keyring_can_verify_without_signing(tmp_path):
    database = tmp_path / "verify-only.sqlite3"
    writer = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=OLD_KEY, receipt_key_id="key-old",
    )
    writer.consume(
        "approval-read-only", request_digest=DIGEST,
        consumer_id="worker", consumed_at=5.0,
    )
    reader = DurableApprovalConsumptionGuard(
        database, receipt_verification_keys={"key-old": OLD_KEY},
    )

    result = reader.verify_lookup("approval-read-only")
    assert result.status == "AUTHENTICATED"
    assert result.key_id == "key-old"
    with pytest.raises(PermissionError, match="verification-only"):
        reader.consume(
            "approval-must-not-downgrade", request_digest=DIGEST,
            consumer_id="worker", consumed_at=6.0,
        )


def test_verify_only_reader_still_reports_revoked_key(tmp_path):
    database = tmp_path / "verify-only-revoked.sqlite3"
    writer = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=OLD_KEY, receipt_key_id="key-old",
    )
    writer.consume(
        "approval-read-only-revoked", request_digest=DIGEST,
        consumer_id="worker", consumed_at=7.0,
    )
    reader = DurableApprovalConsumptionGuard(
        database,
        receipt_verification_keys={"key-old": OLD_KEY},
        revoked_receipt_key_ids={"key-old"},
    )

    result = reader.verify_lookup("approval-read-only-revoked")
    assert result.status == "REVOKED_KEY"
    assert result.receipt is None


def test_verification_only_keyring_rejects_legacy_unsigned_receipts(tmp_path):
    database = tmp_path / "verify-only-legacy.sqlite3"
    legacy_writer = DurableApprovalConsumptionGuard(database)
    legacy_writer.consume(
        "approval-legacy", request_digest=DIGEST,
        consumer_id="legacy-worker", consumed_at=8.0,
    )
    reader = DurableApprovalConsumptionGuard(
        database, receipt_verification_keys={"key-old": OLD_KEY},
    )

    with pytest.raises(
        sqlite3.DatabaseError, match="unauthenticated legacy approval receipt rejected",
    ):
        reader.verify_lookup("approval-legacy")


def test_unsigned_reader_preserves_authenticated_receipt_error_contract(tmp_path):
    database = tmp_path / "unsigned-reader.sqlite3"
    writer = DurableApprovalConsumptionGuard(
        database, receipt_signing_key=OLD_KEY, receipt_key_id="key-old",
    )
    writer.consume(
        "approval-authenticated", request_digest=DIGEST,
        consumer_id="worker", consumed_at=9.0,
    )
    unsigned_reader = DurableApprovalConsumptionGuard(database)

    with pytest.raises(
        sqlite3.DatabaseError, match="requires its verification key",
    ):
        unsigned_reader.verify_lookup("approval-authenticated")



def test_policy_snapshot_requires_exact_host_expected_version(tmp_path):
    guard = DurableApprovalConsumptionGuard(
        tmp_path / "policy-exact.sqlite3",
        receipt_signing_key=NEW_KEY,
        receipt_key_id="key-new",
        receipt_policy_version=12,
    )
    result = guard.verify_lookup(
        "approval-not-present", required_policy_version=12,
    )
    assert result.status == "NOT_PRESENT"
    assert result.policy_version == 12
    assert result.required_policy_version == 12


def test_missing_policy_version_fails_closed_when_version_is_required(tmp_path):
    guard = DurableApprovalConsumptionGuard(
        tmp_path / "policy-missing.sqlite3",
        receipt_signing_key=NEW_KEY,
        receipt_key_id="key-new",
    )
    result = guard.verify_lookup(
        "approval-not-present", required_policy_version=12,
    )
    assert result.status == "POLICY_VERSION_UNAVAILABLE"
    assert result.receipt is None
    assert result.policy_version is None
    assert result.required_policy_version == 12


def test_stale_policy_snapshot_fails_closed(tmp_path):
    guard = DurableApprovalConsumptionGuard(
        tmp_path / "policy-stale.sqlite3",
        receipt_signing_key=NEW_KEY,
        receipt_key_id="key-new",
        receipt_policy_version=11,
    )
    result = guard.verify_lookup(
        "approval-not-present", required_policy_version=12,
    )
    assert result.status == "STALE_POLICY_SNAPSHOT"
    assert result.receipt is None
    assert result.policy_version == 11
    assert result.required_policy_version == 12


def test_newer_policy_snapshot_is_not_silently_accepted_as_expected_version(tmp_path):
    guard = DurableApprovalConsumptionGuard(
        tmp_path / "policy-mismatch.sqlite3",
        receipt_signing_key=NEW_KEY,
        receipt_key_id="key-new",
        receipt_policy_version=13,
    )
    result = guard.verify_lookup(
        "approval-not-present", required_policy_version=12,
    )
    assert result.status == "POLICY_VERSION_MISMATCH"
    assert result.receipt is None
    assert result.policy_version == 13
    assert result.required_policy_version == 12


def test_policy_versions_reject_bool_and_negative_values(tmp_path):
    with pytest.raises(ValueError, match="receipt_policy_version"):
        DurableApprovalConsumptionGuard(
            tmp_path / "policy-invalid-snapshot.sqlite3",
            receipt_policy_version=True,
        )
    guard = DurableApprovalConsumptionGuard(tmp_path / "policy-invalid-expected.sqlite3")
    with pytest.raises(ValueError, match="required_policy_version"):
        guard.verify_lookup("approval", required_policy_version=-1)



def test_stale_policy_blocks_approval_consumption_without_database_mutation(tmp_path):
    from imia.durable_approval_guard import ApprovalPolicyVersionError

    database = tmp_path / "policy-consume.sqlite3"
    guard = DurableApprovalConsumptionGuard(
        database,
        receipt_signing_key=NEW_KEY,
        receipt_key_id="key-new",
        receipt_policy_version=20,
    )
    with pytest.raises(ApprovalPolicyVersionError) as error:
        guard.consume(
            "approval-blocked", request_digest=DIGEST,
            consumer_id="worker", consumed_at=10.0,
            required_policy_version=21,
        )
    assert error.value.status == "STALE_POLICY_SNAPSHOT"
    assert guard.verify_lookup("approval-blocked").status == "NOT_PRESENT"
