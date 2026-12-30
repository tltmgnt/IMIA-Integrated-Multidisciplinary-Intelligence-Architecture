from copy import deepcopy

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.alr_recovery_anchor import (
    ALRRecoveryError,
    assess_crash_recovery,
    create_audit_checkpoint,
    verify_audit_checkpoint,
)
from imia.research_event_store import ResearchEventStore, ZERO_DIGEST, event_digest


def append_test_event(store, session_id, sequence, label, previous_digest):
    event = {
        "sequence": sequence,
        "event_type": "TEST",
        "payload": {"label": label},
        "previous_digest": previous_digest,
    }
    event["event_digest"] = event_digest(event)
    store.append_event(session_id, event)
    return event["event_digest"]


def make_checkpoint(store, key, session_id="s1"):
    return create_audit_checkpoint(
        store=store,
        session_id=session_id,
        repository_commit="a" * 40,
        anchor_id="vault-1",
        anchor_private_key=key,
    )


def test_checkpoint_round_trip_and_match(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    key = Ed25519PrivateKey.generate()
    cp = make_checkpoint(store, key)
    assert verify_audit_checkpoint(
        checkpoint=cp, anchor_public_key=key.public_key()
    )["valid"]
    result = assess_crash_recovery(
        store=store, checkpoint=cp, anchor_public_key=key.public_key()
    )
    assert result["status"] == "MATCH"
    assert result["storage_mutated"] is False


def test_checkpoint_round_trip_nonempty_session(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    key = Ed25519PrivateKey.generate()
    append_test_event(store, "s1", 0, "first", ZERO_DIGEST)
    cp = make_checkpoint(store, key)
    assert assess_crash_recovery(
        store=store, checkpoint=cp, anchor_public_key=key.public_key()
    )["status"] == "MATCH"


def test_tampered_checkpoint_rejected(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    key = Ed25519PrivateKey.generate()
    cp = make_checkpoint(store, key)
    cp["event_count"] = 7
    with pytest.raises(ALRRecoveryError):
        verify_audit_checkpoint(checkpoint=cp, anchor_public_key=key.public_key())


def test_wrong_anchor_key_rejected(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    key = Ed25519PrivateKey.generate()
    cp = make_checkpoint(store, key)
    with pytest.raises(ALRRecoveryError):
        verify_audit_checkpoint(
            checkpoint=cp,
            anchor_public_key=Ed25519PrivateKey.generate().public_key(),
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("event_count", True),
        ("event_count", -1),
        ("sqlite_quick_check", "corrupt"),
        ("anchor_signature_base64", []),
        ("anchor_signature_base64", "%%%"),
        ("repository_commit", "not-a-commit"),
        ("head_digest", "z" * 64),
    ],
)
def test_malformed_checkpoint_fields_rejected(tmp_path, field, value):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    key = Ed25519PrivateKey.generate()
    cp = make_checkpoint(store, key)
    cp[field] = value
    with pytest.raises(ALRRecoveryError):
        verify_audit_checkpoint(checkpoint=cp, anchor_public_key=key.public_key())


def test_local_ahead_with_exact_anchored_prefix(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    key = Ed25519PrivateKey.generate()
    first = append_test_event(store, "s1", 0, "first", ZERO_DIGEST)
    cp = make_checkpoint(store, key)
    append_test_event(store, "s1", 1, "second", first)
    result = assess_crash_recovery(
        store=store, checkpoint=cp, anchor_public_key=key.public_key()
    )
    assert result["status"] == "LOCAL_AHEAD_OF_ANCHOR"
    assert result["recovery_action"] == "QUARANTINE_READ_ONLY"
    assert result["storage_mutated"] is False


def test_local_ahead_with_divergent_prefix_is_not_misclassified(tmp_path):
    anchor_store = ResearchEventStore(tmp_path / "anchor.sqlite")
    local_store = ResearchEventStore(tmp_path / "local.sqlite")
    key = Ed25519PrivateKey.generate()
    append_test_event(anchor_store, "s1", 0, "anchored", ZERO_DIGEST)
    cp = make_checkpoint(anchor_store, key)
    local_head = append_test_event(local_store, "s1", 0, "different", ZERO_DIGEST)
    append_test_event(local_store, "s1", 1, "later", local_head)

    result = assess_crash_recovery(
        store=local_store, checkpoint=cp, anchor_public_key=key.public_key()
    )
    assert result["status"] == "DIVERGED_AT_OR_BEFORE_ANCHOR"
    assert result["recovery_action"] == "QUARANTINE_READ_ONLY"
    assert result["storage_mutated"] is False


def test_equal_length_divergence_is_quarantined(tmp_path):
    anchor_store = ResearchEventStore(tmp_path / "anchor.sqlite")
    local_store = ResearchEventStore(tmp_path / "local.sqlite")
    key = Ed25519PrivateKey.generate()
    append_test_event(anchor_store, "s1", 0, "anchored", ZERO_DIGEST)
    cp = make_checkpoint(anchor_store, key)
    append_test_event(local_store, "s1", 0, "different", ZERO_DIGEST)

    result = assess_crash_recovery(
        store=local_store, checkpoint=cp, anchor_public_key=key.public_key()
    )
    assert result["status"] == "DIVERGED_AT_OR_BEFORE_ANCHOR"
    assert result["storage_mutated"] is False


def test_local_behind_anchor_is_quarantined(tmp_path):
    anchor_store = ResearchEventStore(tmp_path / "anchor.sqlite")
    local_store = ResearchEventStore(tmp_path / "local.sqlite")
    key = Ed25519PrivateKey.generate()
    first = append_test_event(anchor_store, "s1", 0, "first", ZERO_DIGEST)
    append_test_event(anchor_store, "s1", 1, "second", first)
    cp = make_checkpoint(anchor_store, key)
    append_test_event(local_store, "s1", 0, "first", ZERO_DIGEST)

    result = assess_crash_recovery(
        store=local_store, checkpoint=cp, anchor_public_key=key.public_key()
    )
    assert result["status"] == "LOCAL_BEHIND_ANCHOR"
    assert result["recovery_action"] == "QUARANTINE_READ_ONLY"
