from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import pytest
from imia.alr_recovery_anchor import ALRRecoveryError, assess_crash_recovery, create_audit_checkpoint, verify_audit_checkpoint
from imia.research_event_store import ResearchEventStore, event_digest

def test_checkpoint_round_trip_and_match(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    key = Ed25519PrivateKey.generate()
    cp = create_audit_checkpoint(store=store, session_id="s1", repository_commit="a"*40,
                                 anchor_id="vault-1", anchor_private_key=key)
    assert verify_audit_checkpoint(checkpoint=cp, anchor_public_key=key.public_key())["valid"]
    assert assess_crash_recovery(store=store, checkpoint=cp,
                                 anchor_public_key=key.public_key())["status"] == "MATCH"

def test_tampered_checkpoint_rejected(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    key = Ed25519PrivateKey.generate()
    cp = create_audit_checkpoint(store=store, session_id="s1", repository_commit="b"*40,
                                 anchor_id="vault-1", anchor_private_key=key)
    cp["event_count"] = 7
    with pytest.raises(ALRRecoveryError):
        verify_audit_checkpoint(checkpoint=cp, anchor_public_key=key.public_key())

def test_wrong_anchor_rejected(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    key = Ed25519PrivateKey.generate()
    cp = create_audit_checkpoint(store=store, session_id="s1", repository_commit="c"*40,
                                 anchor_id="vault-1", anchor_private_key=key)
    with pytest.raises(ALRRecoveryError):
        verify_audit_checkpoint(checkpoint=cp, anchor_public_key=Ed25519PrivateKey.generate().public_key())

def test_local_ahead_quarantined_without_mutation(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    key = Ed25519PrivateKey.generate()
    cp = create_audit_checkpoint(store=store, session_id="s1", repository_commit="d"*40,
                                 anchor_id="vault-1", anchor_private_key=key)
    event = {"sequence": 0, "event_type": "TEST", "payload": {},
             "previous_digest": "0"*64}
    event["event_digest"] = event_digest(event)
    store.append_event("s1", event)
    result = assess_crash_recovery(store=store, checkpoint=cp, anchor_public_key=key.public_key())
    assert result["status"] == "LOCAL_AHEAD_OF_ANCHOR"
    assert result["recovery_action"] == "QUARANTINE_READ_ONLY"
    assert result["storage_mutated"] is False
