from __future__ import annotations

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_12_witnessed_transparency_log import (
    create_signed_tree_head, leaf_hash, _root,
)
from imia.w27_13_merkle_consistency import generate_consistency_proof
from imia.w27_15_durable_checkpoint_pin_store import (
    CheckpointPinError, advance_checkpoint_pin, initialize_checkpoint_pin,
    read_checkpoint_pin, verify_checkpoint_pin_matches_external,
)


def signed_head(key, leaves, previous=None, issued_at="2026-12-25T00:00:00Z"):
    return create_signed_tree_head(
        log_id="researchos-log", leaves=leaves, issued_at=issued_at,
        authority_private_key=key, previous_tree_head=previous,
    )


def test_initialization_and_atomic_extension_advance(tmp_path):
    key = Ed25519PrivateKey.generate()
    database = tmp_path / "pins.sqlite"
    leaves = [{"event": index} for index in range(7)]
    old = signed_head(key, leaves[:3])
    pin = initialize_checkpoint_pin(
        database=database, tree_head=old, authority_public_key=key.public_key(),
        expected_log_id="researchos-log", verification_time="2026-12-25T00:00:00Z",
    )
    assert pin["tree_head_sha256"] == old["tree_head_sha256"]
    new = signed_head(key, leaves, previous=old, issued_at="2026-12-25T00:01:00Z")
    result = advance_checkpoint_pin(
        database=database, previous_tree_head=old, new_tree_head=new,
        consistency_proof=generate_consistency_proof(leaves, 3),
        authority_public_key=key.public_key(), expected_log_id="researchos-log",
        expected_previous_tree_head_sha256=old["tree_head_sha256"],
        minimum_tree_size=3, verification_time="2026-12-25T00:01:00Z",
    )
    assert result["accepted"]
    assert result["accepted_tree_size"] == 7
    assert result["pin"]["tree_head_sha256"] == new["tree_head_sha256"]
    assert verify_checkpoint_pin_matches_external(
        database=database, log_id="researchos-log",
        authority_public_key=key.public_key(),
        externally_pinned_tree_head_sha256=new["tree_head_sha256"],
        externally_pinned_tree_size=7,
    )["valid"]


def test_initialization_is_insert_only(tmp_path):
    key = Ed25519PrivateKey.generate()
    database = tmp_path / "pins.sqlite"
    head = signed_head(key, [{"event": 1}])
    initialize_checkpoint_pin(
        database=database, tree_head=head, authority_public_key=key.public_key(),
        expected_log_id="researchos-log", verification_time="2026-12-25T00:00:00Z",
    )
    with pytest.raises(CheckpointPinError, match="already initialized"):
        initialize_checkpoint_pin(
            database=database, tree_head=head, authority_public_key=key.public_key(),
            expected_log_id="researchos-log", verification_time="2026-12-25T00:00:00Z",
        )


def test_stale_pin_and_wrong_log_are_rejected(tmp_path):
    key = Ed25519PrivateKey.generate()
    database = tmp_path / "pins.sqlite"
    leaves = [{"event": index} for index in range(4)]
    old = signed_head(key, leaves[:2])
    initialize_checkpoint_pin(
        database=database, tree_head=old, authority_public_key=key.public_key(),
        expected_log_id="researchos-log", verification_time="2026-12-25T00:00:00Z",
    )
    new = signed_head(key, leaves, previous=old)
    with pytest.raises(CheckpointPinError, match="does not match expected log|extension verification failed"):
        advance_checkpoint_pin(
            database=database, previous_tree_head=old, new_tree_head=new,
            consistency_proof=generate_consistency_proof(leaves, 2),
            authority_public_key=key.public_key(), expected_log_id="other-log",
            expected_previous_tree_head_sha256=old["tree_head_sha256"],
            minimum_tree_size=2, verification_time="2026-12-25T00:01:00Z",
        )
    with pytest.raises(CheckpointPinError, match="compare-and-swap conflict"):
        advance_checkpoint_pin(
            database=database, previous_tree_head=old, new_tree_head=new,
            consistency_proof=generate_consistency_proof(leaves, 2),
            authority_public_key=key.public_key(), expected_log_id="researchos-log",
            expected_previous_tree_head_sha256="f" * 64,
            minimum_tree_size=2, verification_time="2026-12-25T00:01:00Z",
        )


def test_replayed_update_is_rejected_after_successful_advance(tmp_path):
    key = Ed25519PrivateKey.generate()
    database = tmp_path / "pins.sqlite"
    leaves = [{"event": index} for index in range(5)]
    old = signed_head(key, leaves[:2])
    initialize_checkpoint_pin(
        database=database, tree_head=old, authority_public_key=key.public_key(),
        expected_log_id="researchos-log", verification_time="2026-12-25T00:00:00Z",
    )
    new = signed_head(key, leaves, previous=old)
    proof = generate_consistency_proof(leaves, 2)
    kwargs = dict(
        database=database, previous_tree_head=old, new_tree_head=new,
        consistency_proof=proof, authority_public_key=key.public_key(),
        expected_log_id="researchos-log",
        expected_previous_tree_head_sha256=old["tree_head_sha256"],
        minimum_tree_size=2, verification_time="2026-12-25T00:01:00Z",
    )
    advance_checkpoint_pin(**kwargs)
    with pytest.raises(CheckpointPinError, match="compare-and-swap conflict"):
        advance_checkpoint_pin(**kwargs)


def test_deleted_database_detected_against_external_pin(tmp_path):
    key = Ed25519PrivateKey.generate()
    database = tmp_path / "pins.sqlite"
    head = signed_head(key, [{"event": 1}, {"event": 2}])
    initialize_checkpoint_pin(
        database=database, tree_head=head, authority_public_key=key.public_key(),
        expected_log_id="researchos-log", verification_time="2026-12-25T00:00:00Z",
    )
    database.unlink()
    result = verify_checkpoint_pin_matches_external(
        database=database, log_id="researchos-log",
        authority_public_key=key.public_key(),
        externally_pinned_tree_head_sha256=head["tree_head_sha256"],
        externally_pinned_tree_size=2,
    )
    assert not result["valid"]
    assert result["rollback_or_state_loss_detected"]


def test_trust_domain_is_namespaced_by_authority_key(tmp_path):
    key_a = Ed25519PrivateKey.generate()
    key_b = Ed25519PrivateKey.generate()
    database = tmp_path / "pins.sqlite"
    head = signed_head(key_a, [{"event": 1}])
    initialize_checkpoint_pin(
        database=database, tree_head=head, authority_public_key=key_a.public_key(),
        expected_log_id="researchos-log", verification_time="2026-12-25T00:00:00Z",
    )
    assert read_checkpoint_pin(
        database=database, log_id="researchos-log",
        authority_public_key=key_b.public_key(),
    ) is None


def test_memory_database_and_malformed_pins_fail_closed():
    key = Ed25519PrivateKey.generate()
    with pytest.raises(CheckpointPinError, match="filesystem database"):
        read_checkpoint_pin(
            database=":memory:", log_id="researchos-log",
            authority_public_key=key.public_key(),
        )
    with pytest.raises(CheckpointPinError, match="lowercase SHA-256"):
        verify_checkpoint_pin_matches_external(
            database="pins.sqlite", log_id="researchos-log",
            authority_public_key=key.public_key(),
            externally_pinned_tree_head_sha256="NOT-A-DIGEST",
            externally_pinned_tree_size=1,
        )
