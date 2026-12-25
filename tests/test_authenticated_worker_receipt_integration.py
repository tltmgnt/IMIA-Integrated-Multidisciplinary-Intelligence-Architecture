import base64

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from imia.research_event_store import ResearchEventStore, event_digest
from imia.research_execution_ledger import ResearchExecutionLedger
from imia.research_worker_receipt import (
    WORKER_RECEIPT_SCHEMA,
    WorkerReceiptAuthenticationError,
    canonical_worker_receipt_bytes,
)


def _prepared_dispatch(database):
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
    ledger = ResearchExecutionLedger(database)
    intent = ledger.prepare_dispatch(
        "session-1", "task-1", 1, {"operation": "calculate"},
    )
    key = intent["idempotency_key"]
    ledger.record_worker_accepted(
        "session-1", "task-1", 1, idempotency_key=key, worker_id="worker-a",
    )
    ledger.record_effect_committed(
        "session-1", "task-1", 1, idempotency_key=key, effect_digest="b" * 64,
    )
    return ledger, key


def _signed_receipt(ledger, key):
    current = ledger.get_dispatch("session-1", "task-1", 1)
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    receipt = {
        "schema": WORKER_RECEIPT_SCHEMA,
        "session_id": "session-1",
        "task_id": "task-1",
        "attempt": 1,
        "idempotency_key": key,
        "payload_digest": current["payload_digest"],
        "worker_id": "worker-a",
        "effect_digest": "b" * 64,
        "outcome": "COMMITTED",
        "worker_key_id": "worker-key-1",
    }
    receipt["signature"] = base64.b64encode(
        private.sign(canonical_worker_receipt_bytes(receipt))
    ).decode("ascii")
    return receipt, {"worker-key-1": public}


def test_ledger_records_receipt_only_after_signature_verification(tmp_path):
    ledger, key = _prepared_dispatch(tmp_path / "worker-auth.sqlite3")
    receipt, keys = _signed_receipt(ledger, key)
    result = ledger.record_authenticated_receipt(
        "session-1", "task-1", 1, idempotency_key=key,
        receipt=receipt, trusted_public_keys=keys,
    )
    assert result["status"] == "RECEIPT_RECORDED"
    assert ledger.verify_dispatch("session-1", "task-1", 1)["receipt_recorded"] is True


def test_invalid_signature_does_not_advance_durable_dispatch(tmp_path):
    ledger, key = _prepared_dispatch(tmp_path / "worker-auth-invalid.sqlite3")
    receipt, keys = _signed_receipt(ledger, key)
    receipt["effect_digest"] = "c" * 64
    with pytest.raises(WorkerReceiptAuthenticationError):
        ledger.record_authenticated_receipt(
            "session-1", "task-1", 1, idempotency_key=key,
            receipt=receipt, trusted_public_keys=keys,
        )
    assert ledger.get_dispatch("session-1", "task-1", 1)["status"] == "EFFECT_COMMITTED"
    assert ledger.reconciliation_required()[0]["status"] == "EFFECT_COMMITTED"
