from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_10_witness_key_registry import create_signed_witness_registry
from imia.w27_11_witness_registry_checkpoints import (
    WitnessCheckpointError,
    create_registry_checkpoint,
    verify_evidence_with_checkpoint_chain,
    verify_registry_checkpoint_chain,
)
from test_w27_10_witness_key_registry import _fixture


def _registry(authority, generation):
    # Reuse valid fixture entries, but create a fresh generation-bound snapshot.
    _, _, _, source = _fixture()
    return create_signed_witness_registry(
        registry_id="registry-chain", generation=generation,
        issued_at=f"2026-12-25T10:0{generation}:00Z",
        entries=source["entries"], authority_private_key=authority,
    )


def test_checkpoint_chain_accepts_complete_genesis_to_head_history():
    authority = Ed25519PrivateKey.generate()
    first = _registry(authority, 1)
    second = _registry(authority, 2)
    cp1 = create_registry_checkpoint(registry=first, authority_private_key=authority)
    cp2 = create_registry_checkpoint(registry=second, authority_private_key=authority,
                                     previous_checkpoint=cp1, event_type="revocation")
    result = verify_registry_checkpoint_chain(
        checkpoints=[cp1, cp2], authority_public_key=authority.public_key(),
        minimum_generation=2,
    )
    assert result["valid"]
    assert result["checkpoint_generation"] == 2
    assert result["head_registry_sha256"] == second["registry_sha256"]
    assert result["external_transparency_log_verified"] is False


def test_checkpoint_chain_rejects_omission_reordering_replay_and_fork():
    authority = Ed25519PrivateKey.generate()
    registries = [_registry(authority, generation) for generation in (1, 2, 3)]
    cp1 = create_registry_checkpoint(registry=registries[0], authority_private_key=authority)
    cp2 = create_registry_checkpoint(registry=registries[1], authority_private_key=authority,
                                     previous_checkpoint=cp1)
    cp3 = create_registry_checkpoint(registry=registries[2], authority_private_key=authority,
                                     previous_checkpoint=cp2)
    def verify(items):
        return verify_registry_checkpoint_chain(
            checkpoints=items, authority_public_key=authority.public_key())

    assert not verify([cp1, cp3])["valid"]
    assert not verify([cp2, cp1, cp3])["valid"]
    assert not verify([cp1, cp2, cp2])["valid"]
    # Build a competing generation-2 branch, then extend it to generation 3.
    # Mixing that branch's generation-3 checkpoint into the original chain
    # must fail because its previous-checkpoint digest names the other branch.
    fork_registry = create_signed_witness_registry(
        registry_id="registry-chain", generation=2,
        issued_at="2026-12-25T11:02:00Z",
        entries=_fixture()[3]["entries"],
        authority_private_key=authority,
    )
    fork_cp2 = create_registry_checkpoint(
        registry=fork_registry,
        authority_private_key=authority,
        previous_checkpoint=cp1,
    )
    fork_cp3 = create_registry_checkpoint(
        registry=registries[2],
        authority_private_key=authority,
        previous_checkpoint=fork_cp2,
    )
    assert verify([cp1, fork_cp2])["valid"]
    assert not verify([cp1, cp2, fork_cp3])["valid"]


def test_checkpoint_tampering_and_stale_checkpoint_fail_closed():
    authority = Ed25519PrivateKey.generate()
    first = _registry(authority, 1)
    cp1 = create_registry_checkpoint(registry=first, authority_private_key=authority)
    changed = dict(cp1, event_type="revocation")
    assert not verify_registry_checkpoint_chain(
        checkpoints=[changed], authority_public_key=authority.public_key())["valid"]
    assert not verify_registry_checkpoint_chain(
        checkpoints=[cp1], authority_public_key=authority.public_key(),
        minimum_generation=2)["valid"]


def test_checkpoint_rejects_wrong_authority_and_nonconsecutive_creation():
    authority = Ed25519PrivateKey.generate()
    registry = _registry(authority, 2)
    try:
        create_registry_checkpoint(registry=registry, authority_private_key=authority)
    except WitnessCheckpointError as exc:
        assert "genesis" in str(exc)
    else:
        raise AssertionError("generation gap must fail")
    cp1 = create_registry_checkpoint(registry=_registry(authority, 1),
                                     authority_private_key=authority)
    assert not verify_registry_checkpoint_chain(
        checkpoints=[cp1], authority_public_key=Ed25519PrivateKey.generate().public_key())["valid"]


def test_evidence_verification_requires_exact_checkpoint_head_registry():
    authority, _, bundle, source_registry = _fixture()
    # Reissue fixture registry as generation 1 so it can anchor a genesis chain.
    registry = create_signed_witness_registry(
        registry_id="registry-chain", generation=1,
        issued_at="2026-12-25T10:03:00Z", entries=source_registry["entries"],
        authority_private_key=authority,
    )
    checkpoint = create_registry_checkpoint(registry=registry,
                                            authority_private_key=authority)
    accepted = verify_evidence_with_checkpoint_chain(
        bundle=bundle, registry=registry, checkpoints=[checkpoint],
        authority_public_key=authority.public_key())
    assert accepted["valid"]
    substituted = create_signed_witness_registry(
        registry_id="registry-chain", generation=1,
        issued_at="2026-12-25T10:04:00Z", entries=source_registry["entries"],
        authority_private_key=authority,
    )
    rejected = verify_evidence_with_checkpoint_chain(
        bundle=bundle, registry=substituted, checkpoints=[checkpoint],
        authority_public_key=authority.public_key())
    assert not rejected["valid"]
    assert any("checkpoint-chain head" in error for error in rejected["errors"])
