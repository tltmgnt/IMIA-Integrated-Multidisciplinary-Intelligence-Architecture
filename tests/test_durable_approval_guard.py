from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor  # noqa: I001

import pytest

from imia.durable_approval_guard import DurableApprovalConsumptionGuard


DIGEST = "a" * 64


def _consume_in_process(args):
    database, index = args
    guard = DurableApprovalConsumptionGuard(database)
    return guard.consume(
        "approval-process-race", request_digest=DIGEST,
        consumer_id=f"process-{index}", consumed_at=30.0 + index,
    )


def test_durable_consumption_survives_new_guard_instance(tmp_path):
    database = tmp_path / "approvals.sqlite3"
    first = DurableApprovalConsumptionGuard(database)
    result = first.consume(
        "approval-1", request_digest=DIGEST, consumer_id="tect", consumed_at=10.0,
    )
    assert result["allowed"] is True

    restarted = DurableApprovalConsumptionGuard(database)
    denied = restarted.consume(
        "approval-1", request_digest=DIGEST, consumer_id="tect", consumed_at=11.0,
    )
    assert denied["allowed"] is False
    assert denied["decision"] == "APPROVAL_ALREADY_CONSUMED"
    assert restarted.lookup("approval-1")["consumed_at"] == 10.0


def test_different_request_cannot_reuse_consumed_approval_id(tmp_path):
    guard = DurableApprovalConsumptionGuard(tmp_path / "approvals.sqlite3")
    guard.consume(
        "approval-1", request_digest=DIGEST, consumer_id="tect", consumed_at=10.0,
    )
    result = guard.consume(
        "approval-1", request_digest="b" * 64, consumer_id="other", consumed_at=11.0,
    )
    assert result["allowed"] is False
    assert result["decision"] == "APPROVAL_ID_CONFLICT"


def test_separate_guard_instances_race_to_one_durable_winner(tmp_path):
    database = tmp_path / "approvals.sqlite3"
    guards = [DurableApprovalConsumptionGuard(database) for _ in range(8)]

    def attempt(index):
        return guards[index].consume(
            "approval-race", request_digest=DIGEST,
            consumer_id=f"worker-{index}", consumed_at=20.0 + index,
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(8)))

    assert sum(result["allowed"] is True for result in results) == 1
    assert sum(result["decision"] == "APPROVAL_ALREADY_CONSUMED" for result in results) == 7


@pytest.mark.parametrize("approval_id,digest,consumer,when", [
    ("", DIGEST, "tect", 1.0),
    ("approval", "not-a-digest", "tect", 1.0),
    ("approval", DIGEST, "", 1.0),
    ("approval", DIGEST, "tect", float("nan")),
])
def test_invalid_consumption_request_is_rejected(tmp_path, approval_id, digest, consumer, when):
    guard = DurableApprovalConsumptionGuard(tmp_path / "approvals.sqlite3")
    with pytest.raises(ValueError):
        guard.consume(
            approval_id, request_digest=digest, consumer_id=consumer, consumed_at=when,
        )


def test_separate_processes_race_to_one_durable_winner(tmp_path):
    database = str(tmp_path / "process-approvals.sqlite3")
    with ProcessPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(_consume_in_process, [(database, i) for i in range(6)]))

    assert sum(result["allowed"] is True for result in results) == 1
    assert sum(result["decision"] == "APPROVAL_ALREADY_CONSUMED"
               for result in results) == 5
