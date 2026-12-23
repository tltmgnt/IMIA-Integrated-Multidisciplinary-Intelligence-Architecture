import sqlite3

import pytest

from m55_attestation import Run, digest, manifest_id
from m56_reproduction_review import Review
from m57_claim_lifecycle import Claim
from m58_persistent_knowledge_ledger import (
    LedgerIntegrityError, PersistentRegistry,
)


def evidence(label):
    manifest = {
        "claim": label, "scope": "propositional",
        "input_digest": digest(label.encode()),
        "expected_output_digest": digest(b"output"),
    }
    mid = manifest_id(manifest)
    runs = [
        Run(mid, "verifier-a", "1", "operator-a", "env-a", "PASS", digest(b"output")),
        Run(mid, "verifier-b", "1", "operator-b", "env-b", "PASS", digest(b"output")),
    ]
    review = Review(mid, "independent-reviewer", True, True, "APPROVE")
    return manifest, runs, review


def test_reopen_reconstructs_claims_evidence_and_history(tmp_path):
    path = tmp_path / "research.sqlite"
    item = evidence("claim-a")
    registry = PersistentRegistry(path)
    registry.register(Claim("a", manifest_id(item[0])))
    registry.submit("a", *item)
    expected_history = registry.history("a")
    expected_head = registry.head_hash()
    assert registry.status("a") == "REVIEWED_CANDIDATE"
    registry.close()

    reopened = PersistentRegistry(path)
    assert reopened.status("a") == "REVIEWED_CANDIDATE"
    assert reopened.history("a") == expected_history
    assert reopened.head_hash() == expected_head
    assert reopened.verify()
    reopened.close()


def test_revocation_survives_restart_and_blocks_dependents(tmp_path):
    path = tmp_path / "revocations.sqlite"
    a, b = evidence("a"), evidence("b")
    registry = PersistentRegistry(path)
    registry.register(Claim("a", manifest_id(a[0])))
    registry.register(Claim("b", manifest_id(b[0]), ("a",)))
    registry.submit("a", *a)
    registry.submit("b", *b)
    assert registry.status("b") == "REVIEWED_CANDIDATE"
    registry.revoke(manifest_id(a[0]))
    assert registry.status("a") == "REVOKED"
    assert registry.status("b") == "BLOCKED"
    registry.close()

    reopened = PersistentRegistry(path)
    assert reopened.status("a") == "REVOKED"
    assert reopened.status("b") == "BLOCKED"
    assert reopened.verify()
    reopened.close()


def test_event_rows_are_append_only(tmp_path):
    path = tmp_path / "append.sqlite"
    registry = PersistentRegistry(path)
    item = evidence("a")
    registry.register(Claim("a", manifest_id(item[0])))
    with pytest.raises(sqlite3.IntegrityError):
        registry._db.execute("UPDATE events SET kind='revoke' WHERE sequence=1")
    with pytest.raises(sqlite3.IntegrityError):
        registry._db.execute("DELETE FROM events WHERE sequence=1")
    registry.close()


def test_altered_history_is_detected(tmp_path):
    path = tmp_path / "tamper.sqlite"
    item = evidence("a")
    registry = PersistentRegistry(path)
    registry.register(Claim("a", manifest_id(item[0])))
    registry.close()

    raw = sqlite3.connect(path)
    raw.execute("DROP TRIGGER events_no_update")
    raw.execute("UPDATE events SET payload='{}' WHERE sequence=1")
    raw.commit()
    raw.close()

    with pytest.raises(LedgerIntegrityError, match="hash mismatch"):
        PersistentRegistry(path)


def test_failed_command_does_not_append_event(tmp_path):
    path = tmp_path / "atomic.sqlite"
    registry = PersistentRegistry(path)
    before = registry.event_count()
    with pytest.raises(ValueError):
        registry.register(Claim("missing-dependency", "manifest", ("unknown",)))
    assert registry.event_count() == before
    registry.close()
