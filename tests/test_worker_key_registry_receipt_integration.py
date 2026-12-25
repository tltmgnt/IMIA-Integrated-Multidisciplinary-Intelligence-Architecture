import base64
import sqlite3

import pytest

cryptography = pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from imia.research_event_store import ResearchEventStore, event_digest
from imia.research_execution_ledger import ResearchExecutionIntegrityError, ResearchExecutionLedger
from imia.research_worker_receipt import (
    WORKER_RECEIPT_SCHEMA,
    WorkerReceiptAuthenticationError,
    canonical_worker_receipt_bytes,
)
from imia.worker_key_registry import WorkerKeyRegistry, WorkerKeyRegistryError


def _authorized_start(database):
    store = ResearchEventStore(database)
    event = {
        "sequence": 0,
        "event_type": "TASK_START_AUTHORIZED",
        "payload": {
            "task_id": "task-1",
            "attempt": 1,
            "adapter_dispatched": False,
            "external_effect_started": False,
        },
        "previous_digest": "0" * 64,
    }
    event["event_digest"] = event_digest(event)
    store.append_event("session-1", event)


def _prepared_dispatch(database):
    _authorized_start(database)
    ledger = ResearchExecutionLedger(database)
    intent = ledger.prepare_dispatch(
        "session-1", "task-1", 1, {"operation": "calculate"}
    )
    key = intent["idempotency_key"]
    ledger.record_worker_accepted(
        "session-1", "task-1", 1,
        idempotency_key=key, worker_id="worker-a",
    )
    ledger.record_effect_committed(
        "session-1", "task-1", 1,
        idempotency_key=key, effect_digest="b" * 64,
    )
    return ledger, key


def _signed_receipt(ledger, key, private_key, key_id="worker-key-1"):
    dispatch = ledger.get_dispatch("session-1", "task-1", 1)
    receipt = {
        "schema": WORKER_RECEIPT_SCHEMA,
        "session_id": "session-1",
        "task_id": "task-1",
        "attempt": 1,
        "idempotency_key": key,
        "payload_digest": dispatch["payload_digest"],
        "worker_id": "worker-a",
        "effect_digest": dispatch["effect_digest"],
        "outcome": "COMMITTED",
        "worker_key_id": key_id,
    }
    receipt["signature"] = base64.b64encode(
        private_key.sign(canonical_worker_receipt_bytes(receipt))
    ).decode("ascii")
    return receipt


def _public_key(private_key):
    return private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


def test_registry_backed_receipt_accepts_active_enrolled_key(tmp_path):
    database = tmp_path / "registry-receipt.sqlite3"
    ledger, key = _prepared_dispatch(database)
    registry = WorkerKeyRegistry(database)
    private_key = Ed25519PrivateKey.generate()
    registry.enroll(
        "worker-key-1", _public_key(private_key),
        actor="host-admin", reason="approved worker enrollment",
        expected_version=0,
    )
    receipt = _signed_receipt(ledger, key, private_key)

    result = ledger.record_authenticated_receipt_from_registry(
        "session-1", "task-1", 1,
        idempotency_key=key, receipt=receipt,
        worker_key_registry=registry,
    )

    assert result["status"] == "RECEIPT_RECORDED"
    assert result["receipt"]["worker_key_id"] == "worker-key-1"
    assert registry.verify_history()["valid"] is True


def test_registry_backed_receipt_rejects_revoked_key(tmp_path):
    database = tmp_path / "revoked-registry-receipt.sqlite3"
    ledger, key = _prepared_dispatch(database)
    registry = WorkerKeyRegistry(database)
    private_key = Ed25519PrivateKey.generate()
    registry.enroll(
        "worker-key-1", _public_key(private_key),
        actor="host-admin", reason="approved worker enrollment",
        expected_version=0,
    )
    registry.revoke(
        "worker-key-1", actor="host-admin",
        reason="worker access terminated", expected_version=1,
    )
    receipt = _signed_receipt(ledger, key, private_key)

    with pytest.raises(WorkerReceiptAuthenticationError, match="trust store"):
        ledger.record_authenticated_receipt_from_registry(
            "session-1", "task-1", 1,
            idempotency_key=key, receipt=receipt,
            worker_key_registry=registry,
        )

    assert ledger.get_dispatch("session-1", "task-1", 1)["status"] == "EFFECT_COMMITTED"


def test_registry_projection_corruption_blocks_receipt_authentication(tmp_path):
    database = tmp_path / "corrupt-registry-receipt.sqlite3"
    ledger, key = _prepared_dispatch(database)
    registry = WorkerKeyRegistry(database)
    private_key = Ed25519PrivateKey.generate()
    registry.enroll(
        "worker-key-1", _public_key(private_key),
        actor="host-admin", reason="approved worker enrollment",
        expected_version=0,
    )
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE worker_key_registry SET status='REVOKED' WHERE key_id=?",
            ("worker-key-1",),
        )
    receipt = _signed_receipt(ledger, key, private_key)

    with pytest.raises(WorkerKeyRegistryError, match="projection"):
        ledger.record_authenticated_receipt_from_registry(
            "session-1", "task-1", 1,
            idempotency_key=key, receipt=receipt,
            worker_key_registry=registry,
        )

    assert ledger.get_dispatch("session-1", "task-1", 1)["status"] == "EFFECT_COMMITTED"
