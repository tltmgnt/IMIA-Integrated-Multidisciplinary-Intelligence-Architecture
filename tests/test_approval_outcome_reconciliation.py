import pytest

from imia.approval_outcome_reconciliation import classify_approval_outcome


APPROVAL = "approval-1"
DIGEST = "a" * 64


def consumption(digest=DIGEST):
    return {"approval_id": APPROVAL, "request_digest": digest}


def transition(digest=DIGEST):
    return {"approval_id": APPROVAL, "request_digest": digest}


@pytest.mark.parametrize(
    ("consumed", "transitioned", "expected"),
    [
        (None, None, "NO_DURABLE_OBSERVATION"),
        (consumption(), None, "CONSUMED_WITHOUT_TRANSITION"),
        (None, transition(), "TRANSITION_WITHOUT_CONSUMPTION"),
        (consumption(), transition(), "CONSISTENT_CONSUMPTION_AND_TRANSITION"),
        (consumption(), transition("b" * 64), "REQUEST_DIGEST_CONFLICT"),
    ],
)
def test_classifies_cross_store_observations_without_mutation(
    consumed, transitioned, expected
):
    result = classify_approval_outcome(
        APPROVAL,
        consumption_receipt=consumed,
        transition_receipt=transitioned,
    )
    assert result["status"] == expected
    assert result["storage_mutated"] is False
    assert result["retry_authorized"] is False
    assert result["evidence_promoted"] is False


def test_rejects_receipt_for_another_approval():
    with pytest.raises(ValueError, match="approval_id mismatch"):
        classify_approval_outcome(
            APPROVAL,
            consumption_receipt={"approval_id": "other", "request_digest": DIGEST},
            transition_receipt=None,
        )


def test_rejects_invalid_digest():
    with pytest.raises(ValueError, match="request_digest is invalid"):
        classify_approval_outcome(
            APPROVAL,
            consumption_receipt={"approval_id": APPROVAL, "request_digest": "bad"},
            transition_receipt=None,
        )


def test_requires_nonempty_approval_id():
    with pytest.raises(ValueError, match="approval_id is required"):
        classify_approval_outcome(
            " ",
            consumption_receipt=None,
            transition_receipt=None,
        )
