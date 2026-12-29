import pytest

from imia.verified_approval_snapshot import reconcile_verified_approval_snapshots


APPROVAL = "approval-verified"
DIGEST = "c" * 64


def call(**overrides):
    args = {
        "approval_id": APPROVAL,
        "consumption_receipt": None,
        "transition_receipt": None,
        "consumption_read_complete": True,
        "consumption_integrity_verified": True,
        "transition_read_complete": True,
        "transition_integrity_verified": True,
    }
    args.update(overrides)
    return reconcile_verified_approval_snapshots(**args)


def test_missing_receipts_are_classified_only_after_both_verified_reads():
    result = call()
    assert result["status"] == "NO_DURABLE_OBSERVATION"
    assert result["snapshot_assurance"] == "COMPLETE_AND_INTEGRITY_VERIFIED_BY_CALLER"


@pytest.mark.parametrize(
    "flag",
    [
        "consumption_read_complete",
        "consumption_integrity_verified",
        "transition_read_complete",
        "transition_integrity_verified",
    ],
)
def test_incomplete_or_unverified_snapshot_blocks_absence_inference(flag):
    result = call(**{flag: False})
    assert result["status"] == "INSUFFICIENT_READ_ASSURANCE"
    assert flag in result["missing_assurance"]
    assert result["retry_authorized"] is False
    assert result["storage_mutated"] is False


def test_verified_matching_receipts_are_consistent():
    receipt = {"approval_id": APPROVAL, "request_digest": DIGEST}
    result = call(
        consumption_receipt=receipt,
        transition_receipt=receipt,
    )
    assert result["status"] == "CONSISTENT_CONSUMPTION_AND_TRANSITION"


def test_verified_digest_conflict_is_quarantined():
    result = call(
        consumption_receipt={"approval_id": APPROVAL, "request_digest": DIGEST},
        transition_receipt={"approval_id": APPROVAL, "request_digest": "d" * 64},
    )
    assert result["status"] == "REQUEST_DIGEST_CONFLICT"
    assert result["recommended_action"] == "QUARANTINE_READ_ONLY"


def test_assurance_flags_must_be_real_booleans():
    with pytest.raises(TypeError, match="must be booleans"):
        call(consumption_read_complete=1)
