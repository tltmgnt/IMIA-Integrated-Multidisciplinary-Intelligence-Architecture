"""Tests for durable ALR signed-evidence verification audit integration."""
from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import sys

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.alr_signed_evidence_audit import (
    ACCEPTED_EVENT,
    REJECTED_EVENT,
    verify_and_record_alr_signed_evidence,
    verify_and_record_alr_evidence_with_trust_policy,
)
from imia.research_event_store import ResearchEventIntegrityError, ResearchEventStore
from imia.alr_trusted_key_policy import ZERO_DIGEST, create_alr_key_entry, create_alr_trust_policy


def _fake_verifier(tmp_path: Path, output: dict, exit_code: int = 0) -> list[str]:
    script = tmp_path / "fake_verifier.py"
    script.write_text(
        "import json, sys\n"
        f"print({json.dumps(json.dumps(output))})\n"
        f"sys.exit({exit_code})\n",
        encoding="utf-8",
    )
    return [sys.executable, str(script)]


def _call(tmp_path: Path, store: ResearchEventStore, command: list[str], **overrides):
    bundle = tmp_path / "bundle.json"
    bundle.write_text('{"schema":"test","evidence":1}', encoding="utf-8")
    args = {
        "bundle_path": bundle,
        "trusted_public_key_hex": "11" * 32,
        "signature_hex": "22" * 64,
        "verifier_command": command,
        "event_store": store,
        "session_id": "alr-session-1",
        "trusted_key_id": "operator-key-01",
        "verifier_commit": "a" * 40,
    }
    args.update(overrides)
    return verify_and_record_alr_signed_evidence(**args)


def _valid_verdict() -> dict:
    return {
        "valid": True,
        "authentication": "ED25519_SIGNATURE_VERIFIED",
        "content_digest": "c" * 64,
        "evidence_verdict": {
            "valid": True,
            "evidence_status": "SOFTWARE_EVIDENCE_VALIDATED_BY_RUST",
        },
    }


def test_valid_signature_result_is_durably_recorded_and_survives_reopen(tmp_path):
    database = tmp_path / "events.sqlite3"
    store = ResearchEventStore(database)
    result = _call(tmp_path, store, _fake_verifier(tmp_path, _valid_verdict()))

    assert result["accepted"] is True
    assert result["audit_event"]["sequence"] == 0
    assert result["scientific_truth_established"] is False
    assert result["real_world_signer_identity_established"] is False

    reopened = ResearchEventStore(database)
    events = reopened.read_events("alr-session-1")
    assert len(events) == 1
    assert events[0]["event_type"] == ACCEPTED_EVENT
    assert events[0]["payload"]["trusted_key_id"] == "operator-key-01"
    assert events[0]["payload"]["signature_sha256"]
    assert "signature_hex" not in events[0]["payload"]
    assert reopened.verify("alr-session-1")["valid"] is True


def test_invalid_signature_attempt_is_durably_recorded(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    rejected = {
        "valid": False,
        "authentication": "REJECTED",
        "error": "evidence signature verification failed",
    }
    result = _call(tmp_path, store, _fake_verifier(tmp_path, rejected, exit_code=2))

    assert result["accepted"] is False
    assert result["failure_class"] == "VERIFIER_REJECTED"
    events = store.read_events("alr-session-1")
    assert len(events) == 1
    assert events[0]["event_type"] == REJECTED_EVENT
    assert events[0]["payload"]["failure_class"] == "VERIFIER_REJECTED"


def test_multiple_attempts_extend_existing_hash_chain(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    _call(tmp_path, store, _fake_verifier(tmp_path, _valid_verdict()))
    rejected = {"valid": False, "authentication": "REJECTED", "error": "tampered"}
    result = _call(tmp_path, store, _fake_verifier(tmp_path, rejected, exit_code=2))

    events = store.read_events("alr-session-1")
    assert [event["sequence"] for event in events] == [0, 1]
    assert [event["event_type"] for event in events] == [ACCEPTED_EVENT, REJECTED_EVENT]
    assert result["audit_event"]["sequence"] == 1
    assert store.verify("alr-session-1")["event_count"] == 2


def test_invalid_key_and_signature_hex_are_not_persisted_as_raw_secrets(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    rejected = {
        "valid": False,
        "authentication": "REJECTED",
        "error": "invalid public key",
    }
    result = _call(
        tmp_path,
        store,
        _fake_verifier(tmp_path, rejected, exit_code=2),
        trusted_public_key_hex="€" * 32,
        signature_hex="not-hex",
    )
    assert result["accepted"] is False
    payload = store.read_events("alr-session-1")[0]["payload"]
    assert payload["trusted_key_fingerprint_sha256"] is None
    assert payload["signature_sha256"] is None
    assert "trusted_public_key_hex" not in payload
    assert "signature_hex" not in payload


def test_missing_bundle_is_recorded_as_rejection(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    result = _call(
        tmp_path,
        store,
        _fake_verifier(tmp_path, _valid_verdict()),
        bundle_path=tmp_path / "missing.json",
    )
    assert result["accepted"] is False
    assert result["failure_class"].startswith("bundle_read_error:")
    assert store.read_events("alr-session-1")[0]["event_type"] == REJECTED_EVENT


def test_preexisting_corrupt_event_chain_blocks_acceptance(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    event = {
        "sequence": 0,
        "event_type": "TAMPERED",
        "payload": {},
        "previous_digest": "0" * 64,
        "event_digest": "f" * 64,
    }
    # Deliberately insert through SQLite to simulate an untrusted/corrupt store.
    with sqlite3.connect(store.database) as connection:
        connection.execute(
            "INSERT INTO session_heads(session_id, event_count, head_digest) VALUES (?, ?, ?)",
            ("alr-session-1", 1, "f" * 64),
        )
        connection.execute(
            "INSERT INTO research_events(session_id, sequence, event_json, event_digest) VALUES (?, ?, ?, ?)",
            ("alr-session-1", 0, json.dumps(event), "f" * 64),
        )

    with pytest.raises(ResearchEventIntegrityError):
        _call(tmp_path, store, _fake_verifier(tmp_path, _valid_verdict()))


def test_timeout_is_durably_recorded(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    script = tmp_path / "slow_verifier.py"
    script.write_text("import time; time.sleep(2)\n", encoding="utf-8")
    result = _call(
        tmp_path, store, [sys.executable, str(script)], timeout_seconds=0.05
    )
    assert result["accepted"] is False
    assert result["failure_class"] == "VERIFIER_TIMEOUT"
    assert store.read_events("alr-session-1")[0]["event_type"] == REJECTED_EVENT


def test_event_store_append_failure_never_returns_success(tmp_path):
    class FailingStore(ResearchEventStore):
        def append_event(self, session_id, event):
            raise OSError("injected persistence failure")

    store = FailingStore(tmp_path / "events.sqlite3")
    with pytest.raises(OSError, match="injected persistence failure"):
        _call(tmp_path, store, _fake_verifier(tmp_path, _valid_verdict()))


def test_unavailable_verifier_is_durably_recorded(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    result = _call(
        tmp_path,
        store,
        [str(tmp_path / "missing-verifier")],
    )
    assert result["accepted"] is False
    assert result["failure_class"] == "VERIFIER_UNAVAILABLE"
    assert store.read_events("alr-session-1")[0]["event_type"] == REJECTED_EVENT



def _trusted_policy_fixture():
    authority = Ed25519PrivateKey.generate()
    signer = Ed25519PrivateKey.generate()
    entry = create_alr_key_entry(
        policy_id="audit-policy", key_id="alr-lab-key",
        signer_private_key=signer, scopes=["alr:evidence:sign"],
        not_before="2026-01-01T00:00:00Z", not_after="2028-01-01T00:00:00Z",
    )
    policy = create_alr_trust_policy(
        policy_id="audit-policy", generation=3, previous_digest="a" * 64,
        issued_at="2026-12-29T00:00:00Z", entries=[entry],
        authority_private_key=authority,
    )
    return authority, policy


def test_policy_authorized_verification_binds_snapshot_to_audit_event(tmp_path):
    authority, policy = _trusted_policy_fixture()
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    bundle = tmp_path / "bundle.json"
    bundle.write_text('{"schema":"test","evidence":1}', encoding="utf-8")
    result = verify_and_record_alr_evidence_with_trust_policy(
        bundle_path=bundle, signature_hex="22" * 64, trust_policy=policy,
        authority_public_key=authority.public_key(), key_id="alr-lab-key",
        required_scope="alr:evidence:sign", verification_time="2026-12-29T00:00:00Z",
        minimum_policy_generation=3, expected_policy_predecessor_digest="a" * 64,
        verifier_command=_fake_verifier(tmp_path, _valid_verdict()),
        event_store=store, session_id="alr-policy-session", verifier_commit="b" * 40,
    )
    assert result["accepted"] is True
    payload = store.read_events("alr-policy-session")[0]["payload"]
    assert payload["trust_policy_binding"]["policy_generation"] == 3
    assert payload["trust_policy_binding"]["policy_digest_sha256"] == policy["policy_digest_sha256"]
    assert payload["trust_policy_binding"]["authorized"] is True


def test_policy_denial_is_durably_recorded_without_running_verifier(tmp_path):
    authority, policy = _trusted_policy_fixture()
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    bundle = tmp_path / "bundle.json"
    bundle.write_text('{"schema":"test","evidence":1}', encoding="utf-8")
    result = verify_and_record_alr_evidence_with_trust_policy(
        bundle_path=bundle, signature_hex="22" * 64, trust_policy=policy,
        authority_public_key=authority.public_key(), key_id="alr-lab-key",
        required_scope="alr:policy:approve", verification_time="2026-12-29T00:00:00Z",
        minimum_policy_generation=3, expected_policy_predecessor_digest="a" * 64,
        verifier_command=[str(tmp_path / "verifier-must-not-run")],
        event_store=store, session_id="alr-denied-session", verifier_commit="b" * 40,
    )
    assert result["accepted"] is False
    assert result["failure_class"] == "TRUST_POLICY_DENIED"
    payload = store.read_events("alr-denied-session")[0]["payload"]
    assert payload["trust_policy_binding"]["authorized"] is False
    assert payload["failure_class"] == "TRUST_POLICY_DENIED"
