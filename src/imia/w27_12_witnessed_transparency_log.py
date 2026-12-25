from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

SCHEMA = "imia.w27-12.signed-transparency-tree-head.v1"
GENESIS = "0" * 64


class TransparencyLogError(ValueError):
    """Raised when a transparency-log input is malformed."""


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _sha(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def _hex_digest(value: Any, field: str) -> bytes:
    if not isinstance(value, str) or len(value) != 64:
        raise TransparencyLogError(f"{field} must be a SHA-256 hex digest")
    try:
        result = bytes.fromhex(value)
    except ValueError as exc:
        raise TransparencyLogError(f"{field} must be hexadecimal") from exc
    if len(result) != 32:
        raise TransparencyLogError(f"{field} must be a SHA-256 hex digest")
    return result


def leaf_hash(leaf: Any) -> bytes:
    """RFC-6962-style domain-separated hash of a canonical JSON leaf."""
    return _sha(b"\\x00" + _canonical(leaf))


def _node_hash(left: bytes, right: bytes) -> bytes:
    return _sha(b"\\x01" + left + right)


def _split(size: int) -> int:
    if size < 2:
        raise TransparencyLogError("a tree split requires at least two leaves")
    return 1 << ((size - 1).bit_length() - 1)


def _root(hashes: Sequence[bytes]) -> bytes:
    if not hashes:
        return _sha(b"")
    if len(hashes) == 1:
        return hashes[0]
    k = _split(len(hashes))
    return _node_hash(_root(hashes[:k]), _root(hashes[k:]))


def inclusion_proof(leaves: Sequence[Any], index: int) -> list[str]:
    """Return the audit path for a zero-based leaf index."""
    if isinstance(index, bool) or not isinstance(index, int):
        raise TransparencyLogError("index must be an integer")
    if not 0 <= index < len(leaves):
        raise TransparencyLogError("index is outside the tree")
    hashes = [leaf_hash(item) for item in leaves]

    def build(items: Sequence[bytes], offset: int) -> list[bytes]:
        if len(items) == 1:
            return []
        k = _split(len(items))
        if offset < k:
            return build(items[:k], offset) + [_root(items[k:])]
        return build(items[k:], offset - k) + [_root(items[:k])]

    return [item.hex() for item in build(hashes, index)]


def verify_inclusion_proof(
    *, leaf: Any, index: int, tree_size: int, proof: Sequence[str],
    expected_root: str,
) -> bool:
    """Verify a leaf audit path using RFC-6962 tree hashing."""
    if (isinstance(index, bool) or not isinstance(index, int)
            or isinstance(tree_size, bool) or not isinstance(tree_size, int)
            or tree_size < 1 or not 0 <= index < tree_size):
        return False
    try:
        root = _hex_digest(expected_root, "expected_root")
        path = [_hex_digest(item, "proof item") for item in proof]
        fn, sn = index, tree_size - 1
        value = leaf_hash(leaf)
        for sibling in path:
            if fn & 1 or fn == sn:
                value = _node_hash(sibling, value)
                while fn and not (fn & 1):
                    fn >>= 1
                    sn >>= 1
            else:
                value = _node_hash(value, sibling)
            fn >>= 1
            sn >>= 1
        return sn == 0 and value == root
    except (TransparencyLogError, TypeError, ValueError):
        return False


def create_signed_tree_head(
    *, log_id: str, leaves: Sequence[Any], issued_at: str,
    authority_private_key: Ed25519PrivateKey,
    previous_tree_head: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Sign a tree head linked to the previously pinned head."""
    if not isinstance(authority_private_key, Ed25519PrivateKey):
        raise TransparencyLogError("authority_private_key must be Ed25519")
    if not isinstance(log_id, str) or not log_id.strip():
        raise TransparencyLogError("log_id must be non-empty")
    if not isinstance(issued_at, str) or not issued_at.strip():
        raise TransparencyLogError("issued_at must be non-empty")
    if not isinstance(leaves, Sequence) or isinstance(leaves, (str, bytes)):
        raise TransparencyLogError("leaves must be a sequence")
    if not leaves:
        raise TransparencyLogError("a published tree must contain at least one leaf")
    hashes = [leaf_hash(item) for item in leaves]
    previous_digest = GENESIS
    if previous_tree_head is not None:
        if not isinstance(previous_tree_head, Mapping):
            raise TransparencyLogError("previous_tree_head must be an object")
        previous_digest = previous_tree_head.get("tree_head_sha256")
        _hex_digest(previous_digest, "previous tree-head digest")
        if previous_tree_head.get("log_id") != log_id:
            raise TransparencyLogError("previous tree head belongs to another log")
        old_size = previous_tree_head.get("tree_size")
        if isinstance(old_size, bool) or not isinstance(old_size, int) or old_size >= len(leaves):
            raise TransparencyLogError("new tree must strictly extend the previous tree")
    core = {
        "schema": SCHEMA,
        "log_id": log_id,
        "tree_size": len(hashes),
        "root_sha256": _root(hashes).hex(),
        "issued_at": issued_at,
        "previous_tree_head_sha256": previous_digest,
        "authority_public_key_raw_hex": authority_private_key.public_key()
            .public_bytes_raw().hex(),
    }
    digest = hashlib.sha256(_canonical(core)).hexdigest()
    signature = authority_private_key.sign(bytes.fromhex(digest)).hex()
    return {**core, "tree_head_sha256": digest, "signature_hex": signature}


def verify_signed_tree_head(
    *, tree_head: Mapping[str, Any], authority_public_key: Ed25519PublicKey,
    pinned_previous_tree_head_sha256: str | None = None,
    minimum_tree_size: int = 0,
) -> dict[str, Any]:
    """Verify signature, digest, authority pin, and optional prior-head continuity."""
    errors: list[str] = []
    try:
        if not isinstance(tree_head, Mapping):
            raise TransparencyLogError("tree_head must be an object")
        if not isinstance(authority_public_key, Ed25519PublicKey):
            raise TransparencyLogError("authority_public_key must be Ed25519")
        core_keys = (
            "schema", "log_id", "tree_size", "root_sha256", "issued_at",
            "previous_tree_head_sha256", "authority_public_key_raw_hex",
        )
        core = {key: tree_head[key] for key in core_keys}
        if core["schema"] != SCHEMA:
            raise TransparencyLogError("unsupported tree-head schema")
        size = core["tree_size"]
        if isinstance(size, bool) or not isinstance(size, int) or size < 1:
            raise TransparencyLogError("tree_size must be a positive integer")
        if isinstance(minimum_tree_size, bool) or not isinstance(minimum_tree_size, int):
            raise TransparencyLogError("minimum_tree_size must be an integer")
        if size < minimum_tree_size:
            raise TransparencyLogError("tree head is below the pinned minimum size")
        _hex_digest(core["root_sha256"], "root_sha256")
        _hex_digest(core["previous_tree_head_sha256"], "previous_tree_head_sha256")
        supplied_key = bytes.fromhex(core["authority_public_key_raw_hex"])
        expected_key = authority_public_key.public_bytes_raw()
        if supplied_key != expected_key:
            raise TransparencyLogError("tree-head authority does not match pinned key")
        digest = hashlib.sha256(_canonical(core)).hexdigest()
        if tree_head.get("tree_head_sha256") != digest:
            raise TransparencyLogError("tree-head digest mismatch")
        signature = bytes.fromhex(tree_head["signature_hex"])
        authority_public_key.verify(signature, bytes.fromhex(digest))
        if pinned_previous_tree_head_sha256 is not None:
            _hex_digest(pinned_previous_tree_head_sha256, "pinned previous digest")
            if core["previous_tree_head_sha256"] != pinned_previous_tree_head_sha256:
                raise TransparencyLogError("tree head does not extend the pinned prior head")
        return {"valid": True, "tree_size": size, "root_sha256": core["root_sha256"],
                "tree_head_sha256": digest, "errors": []}
    except (KeyError, TypeError, ValueError, InvalidSignature) as exc:
        errors.append(str(exc) or "invalid signature")
        return {"valid": False, "errors": errors}


def detect_split_view(first: Mapping[str, Any], second: Mapping[str, Any]) -> bool:
    """Return True when same-log, same-size heads disagree on their tree root."""
    return (
        isinstance(first, Mapping) and isinstance(second, Mapping)
        and first.get("log_id") == second.get("log_id")
        and first.get("tree_size") == second.get("tree_size")
        and first.get("root_sha256") != second.get("root_sha256")
    )
