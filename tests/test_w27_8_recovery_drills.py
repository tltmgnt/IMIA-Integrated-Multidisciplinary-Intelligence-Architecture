from __future__ import annotations

import hashlib
import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_5_trust_anchor import SQLiteTrustAnchor, create_anchor_update_request
from imia.w27_7_receipt_archive import create_receipt_archive, verify_receipt_archive
from imia.w27_8_recovery_drills import (
    RecoveryDrillError, run_recovery_drill, approve_recovery_reconciliation,
    verify_operator_disposition, CRASH_POINTS,
)


def _archive():
    root, admin, service = (Ed25519PrivateKey.generate() for _ in range(3))
    root_fp = hashlib.sha256(root.public_key().public_bytes_raw()).hexdigest()
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as directory:
        anchor = SQLiteTrustAnchor(database=Path(directory) / "anchor.db",
            authorization_public_key=admin.public_key(), receipt_private_key=service)
        request = create_anchor_update_request(request_id="drill-event-1",
            root_fingerprint=root_fp, expected_sequence=0, expected_snapshot_sha256=None,
            next_sequence=1, next_snapshot_sha256="a" * 64,
            authorization_private_key=admin)
        receipt = anchor.compare_and_swap(request=request)
    archive = create_receipt_archive(root_fingerprint=root_fp, receipts=[receipt],
                                     service_public_key=service.public_key())
    verified = verify_receipt_archive(archive=archive, service_public_key=service.public_key())
    assert verified["valid"]
    verified["archive_sha256"] = archive["archive_sha256"]
    return verified


def test_all_crash_boundaries_replay_and_rollback_are_detected():
    report = run_recovery_drill(archive_verification=_archive(), local_sequence=0,
        local_snapshot_sha256=None, observed_high_watermark=1,
        replayed_request_ids=["same-id", "same-id"], attempted_restore_sequence=0)
    assert report["passed"]
    assert report["checks"]["all_crash_points_exercised"]
    assert report["rollback_detected"]
    assert report["duplicate_replay_ids_detected"] == ["same-id"]
    assert {item["crash_point"] for item in report["crash_scenarios"]} == set(CRASH_POINTS)
    assert report["production_state_mutated"] is False
    assert report["operational_execution_established"] is False


def test_operator_disposition_is_bound_to_exact_report_and_non_mutating():
    report = run_recovery_drill(archive_verification=_archive(), local_sequence=1,
        local_snapshot_sha256="a" * 64, observed_high_watermark=1,
        attempted_restore_sequence=1)
    assert report["passed"]
    record = approve_recovery_reconciliation(report=report,
        expected_report_sha256=report["report_sha256"], operator_id="operator-17",
        decision="APPROVE_RECONCILIATION",
        rationale="Reviewed verified archive and matching local state.")
    verified = verify_operator_disposition(report=report, disposition=record)
    assert verified["valid"]
    assert record["state_change_executed"] is False
    assert record["operator_identity_authenticated"] is False


def test_operator_cannot_approve_failed_drill():
    report = run_recovery_drill(archive_verification=_archive(), local_sequence=0,
        local_snapshot_sha256=None, observed_high_watermark=1,
        crash_points=["before_anchor_commit"], attempted_restore_sequence=0)
    assert not report["passed"]
    with pytest.raises(RecoveryDrillError, match="failed recovery drill"):
        approve_recovery_reconciliation(report=report,
            expected_report_sha256=report["report_sha256"], operator_id="operator-17",
            decision="APPROVE_RECONCILIATION", rationale="attempt")


def test_modified_report_or_wrong_digest_rejected():
    report = run_recovery_drill(archive_verification=_archive(), local_sequence=1,
        local_snapshot_sha256="a" * 64, observed_high_watermark=1)
    with pytest.raises(RecoveryDrillError, match="digest mismatch"):
        approve_recovery_reconciliation(report=report, expected_report_sha256="0" * 64,
            operator_id="operator-17", decision="ESCALATE", rationale="review")


def test_invalid_archive_and_high_watermark_regression_fail_closed():
    verified = _archive()
    with pytest.raises(RecoveryDrillError, match="verified receipt archive"):
        run_recovery_drill(archive_verification={"valid": False}, local_sequence=0,
            local_snapshot_sha256=None, observed_high_watermark=0)
    with pytest.raises(RecoveryDrillError, match="below a known sequence"):
        run_recovery_drill(archive_verification=verified, local_sequence=1,
            local_snapshot_sha256="a" * 64, observed_high_watermark=0)



@pytest.mark.parametrize(
    ("attempted_restore_sequence", "expected_rollback"),
    [(None, False), (1, False), (2, False), (0, True)],
)
def test_restore_at_or_above_high_watermark_is_not_misclassified_as_rollback(
    attempted_restore_sequence, expected_rollback
):
    report = run_recovery_drill(
        archive_verification=_archive(),
        local_sequence=1,
        local_snapshot_sha256="a" * 64,
        observed_high_watermark=1,
        attempted_restore_sequence=attempted_restore_sequence,
    )
    assert report["rollback_detected"] is expected_rollback
    assert report["checks"]["rollback_below_high_watermark_detected"]
    assert report["passed"]


@pytest.mark.parametrize(
    ("sequence", "digest"),
    [(0, "a" * 64), (1, None), (1, "not-a-digest")],
)
def test_local_sequence_and_snapshot_digest_must_be_consistent(sequence, digest):
    with pytest.raises(RecoveryDrillError, match="local_snapshot_sha256"):
        run_recovery_drill(
            archive_verification=_archive(),
            local_sequence=sequence,
            local_snapshot_sha256=digest,
            observed_high_watermark=1,
        )


def test_same_sequence_with_different_snapshot_digests_is_diverged():
    report = run_recovery_drill(
        archive_verification=_archive(),
        local_sequence=1,
        local_snapshot_sha256="b" * 64,
        observed_high_watermark=1,
    )
    assert report["archive_head_snapshot_sha256"] == "a" * 64
    assert report["initial_local_snapshot_sha256"] == "b" * 64
    assert all(
        item["recovery_state"] == "DIVERGED"
        for item in report["crash_scenarios"]
    )
