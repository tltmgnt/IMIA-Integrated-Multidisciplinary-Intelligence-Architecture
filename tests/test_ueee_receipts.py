import pytest

from imia.research_event_store import ResearchEventStore
from imia.ueee_receipts import (
    EXECUTION_RECORDED,
    RECOVERY_RECORDED,
    UEEEReceiptError,
    persist_execution_receipt,
    persist_recovery_receipt,
)

INVENTORY_DIGEST = "b" * 64
COMMIT = "a" * 40


def execution_receipt(**overrides):
    value = {
        "scenario_id": "A01",
        "occurrence_id": "occ-1",
        "source_commit": COMMIT,
        "handler_ref": "handler:intake:missing-input:v1",
        "executor_id": "worker-a",
        "environment_id": "sandbox-a",
        "attempt": 1,
        "evidence_refs": ["artifact:sha256:fixture"],
        "disposition": "BLOCKED",
        "recovery": "ESCALATE",
        "summary": "Missing required input; no side effect performed.",
        "promotion": "NOT_AUTHORIZED",
    }
    value.update(overrides)
    return value


def test_execution_receipt_is_hash_chained_and_never_promotes(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    event = persist_execution_receipt(
        store, "ueee-session", execution_receipt(), inventory_digest=INVENTORY_DIGEST
    )
    assert event["event_type"] == EXECUTION_RECORDED
    assert event["payload"]["promotion"] == "NOT_AUTHORIZED"
    assert event["payload"]["assurance_boundary"]["coverage_promoted"] is False
    assert store.verify("ueee-session")["valid"] is True


def test_both_identifier_families_are_accepted_and_unknown_ids_rejected(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    for index, scenario_id in enumerate(("X20", "E160")):
        persist_execution_receipt(
            store, "ueee-session",
            execution_receipt(scenario_id=scenario_id, occurrence_id=f"occ-{index}"),
            inventory_digest=INVENTORY_DIGEST,
        )
    with pytest.raises(UEEEReceiptError, match="unknown or malformed"):
        persist_execution_receipt(
            store, "ueee-session", execution_receipt(scenario_id="E161"),
            inventory_digest=INVENTORY_DIGEST,
        )


def test_stale_or_malformed_inventory_binding_is_rejected_without_append(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    with pytest.raises(UEEEReceiptError, match="inventory_digest"):
        persist_execution_receipt(store, "session", execution_receipt(), inventory_digest="bad")
    assert store.read_events("session") == []


def test_duplicate_occurrence_is_rejected(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    receipt = execution_receipt()
    persist_execution_receipt(store, "session", receipt, inventory_digest=INVENTORY_DIGEST)
    with pytest.raises(UEEEReceiptError, match="duplicate occurrence"):
        persist_execution_receipt(store, "session", receipt, inventory_digest=INVENTORY_DIGEST)


def test_execution_receipt_cannot_promote_claim_or_coverage(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    with pytest.raises(UEEEReceiptError, match="cannot authorize"):
        persist_execution_receipt(
            store, "session", execution_receipt(promotion="ACCEPTED"),
            inventory_digest=INVENTORY_DIGEST,
        )
    assert store.read_events("session") == []


def test_non_idempotent_recovery_is_new_linked_attempt(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    persist_execution_receipt(
        store, "session", execution_receipt(), inventory_digest=INVENTORY_DIGEST
    )
    recovery = {
        "scenario_id": "A01",
        "original_occurrence_id": "occ-1",
        "recovery_occurrence_id": "occ-2",
        "source_commit": COMMIT,
        "executor_id": "worker-b",
        "attempt": 2,
        "original_attempt": 1,
        "operation_idempotent": False,
        "linked_to_original": True,
        "evidence_refs": ["artifact:recovery:sha256:fixture"],
        "action": "CREATE_LINKED_ATTEMPT",
    }
    event = persist_recovery_receipt(
        store, "session", recovery, inventory_digest=INVENTORY_DIGEST
    )
    assert event["event_type"] == RECOVERY_RECORDED
    assert event["payload"]["assurance_boundary"]["original_occurrence_preserved"]
    assert store.verify("session")["valid"] is True


def test_non_idempotent_same_attempt_and_unlinked_recovery_fail(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    recovery = {
        "scenario_id": "E001",
        "original_occurrence_id": "orig",
        "recovery_occurrence_id": "retry",
        "source_commit": COMMIT,
        "executor_id": "worker-b",
        "attempt": 1,
        "original_attempt": 1,
        "operation_idempotent": False,
        "linked_to_original": True,
        "evidence_refs": ["artifact:recovery"],
        "action": "RETRY",
    }
    with pytest.raises(UEEEReceiptError, match="newer linked attempt"):
        persist_recovery_receipt(store, "session", recovery, inventory_digest=INVENTORY_DIGEST)
    recovery["attempt"] = 2
    recovery["linked_to_original"] = False
    with pytest.raises(UEEEReceiptError, match="must link"):
        persist_recovery_receipt(store, "session", recovery, inventory_digest=INVENTORY_DIGEST)
    assert store.read_events("session") == []


def test_recovery_requires_existing_matching_original_occurrence(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    recovery = {
        "scenario_id": "A01",
        "original_occurrence_id": "missing",
        "recovery_occurrence_id": "retry",
        "source_commit": COMMIT,
        "executor_id": "worker-b",
        "attempt": 2,
        "original_attempt": 1,
        "operation_idempotent": False,
        "linked_to_original": True,
        "evidence_refs": ["artifact:recovery"],
        "action": "CREATE_LINKED_ATTEMPT",
    }
    with pytest.raises(UEEEReceiptError, match="not present"):
        persist_recovery_receipt(store, "session", recovery, inventory_digest=INVENTORY_DIGEST)
    persist_execution_receipt(
        store, "session", execution_receipt(), inventory_digest=INVENTORY_DIGEST
    )
    recovery["original_occurrence_id"] = "occ-1"
    recovery["scenario_id"] = "E001"
    with pytest.raises(UEEEReceiptError, match="original scenario"):
        persist_recovery_receipt(store, "session", recovery, inventory_digest=INVENTORY_DIGEST)
    assert len(store.read_events("session")) == 1
