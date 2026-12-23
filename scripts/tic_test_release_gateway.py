#!/usr/bin/env python3
"""Dual-control, single-use release gate for a frozen TIC test inventory.

This module gates the supported application path only. It is not a substitute
for OS/object-store ACLs: anyone with direct read access to the inventory can
bypass it.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import sqlite3
import stat
from datetime import datetime, timezone
from pathlib import Path


class ReleaseGatewayError(ValueError):
    """A release token or release request is invalid."""


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _read_confined_regular_file(path, root, label):
    """Read bytes from an opened descriptor after confinement and type checks.

    O_NOFOLLOW protects the final path component where the platform provides
    it. The trusted release tree must still be immutable to untrusted writers;
    this function is not a substitute for directory ACLs or object-store policy.
    """
    try:
        resolved = Path(path).resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ReleaseGatewayError(f"{label} must resolve to an existing file: {exc}") from exc
    if not resolved.is_relative_to(root):
        raise ReleaseGatewayError(
            f"{label} must be a regular file beneath the configured release root"
        )
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(str(resolved), flags)
    except OSError as exc:
        raise ReleaseGatewayError(f"{label} could not be opened safely: {exc}") from exc
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ReleaseGatewayError(
                f"{label} must be a regular file beneath the configured release root"
            )
        with os.fdopen(descriptor, "rb") as stream:
            descriptor = -1
            return stream.read()
    except OSError as exc:
        raise ReleaseGatewayError(f"{label} could not be read safely: {exc}") from exc
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def _load_private(path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    try:
        key = serialization.load_pem_private_key(Path(path).read_bytes(), password=None)
    except (OSError, ValueError, TypeError) as exc:
        raise ReleaseGatewayError(f"cannot load release signing key: {exc}") from exc
    if not isinstance(key, Ed25519PrivateKey):
        raise ReleaseGatewayError("release signing keys must be Ed25519")
    return key


def _load_public(path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    try:
        key = serialization.load_pem_public_key(Path(path).read_bytes())
    except (OSError, ValueError, TypeError) as exc:
        raise ReleaseGatewayError(f"cannot load trusted release key: {exc}") from exc
    if not isinstance(key, Ed25519PublicKey):
        raise ReleaseGatewayError("trusted release keys must be Ed25519")
    return key


def _raw_public(key):
    from cryptography.hazmat.primitives import serialization
    return key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )


def issue_release_token(*, token_id, ledger_id, split_id, authorization_event_sha256,
                        split_manifest_sha256, protocol_version, inventory_sha256,
                        candidate_sha256, custodian_id, evaluator_id, issued_at, expires_at,
                        custodian_private_key_path, evaluator_private_key_path):
    """Create a token requiring distinct custodian and evaluator signatures."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from datetime import datetime
    if not all(isinstance(v, str) and v.strip() for v in (
        token_id, ledger_id, split_id, protocol_version, custodian_id, evaluator_id
    )):
        raise ReleaseGatewayError("token, split, custodian, and evaluator IDs are required")
    if custodian_id == evaluator_id:
        raise ReleaseGatewayError("custodian and evaluator identities must be distinct")
    for name, digest in (("authorization event", authorization_event_sha256),
                         ("split manifest", split_manifest_sha256),
                         ("inventory", inventory_sha256), ("candidate", candidate_sha256)):
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ReleaseGatewayError(f"{name} SHA-256 must be 64 lowercase hexadecimal characters")
    try:
        start = datetime.fromisoformat(issued_at.replace("Z", "+00:00"))
        end = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
        if start.tzinfo is None or end.tzinfo is None or end <= start:
            raise ValueError("timestamps must be timezone-aware and expiry must follow issue time")
    except (AttributeError, TypeError, ValueError) as exc:
        raise ReleaseGatewayError(f"invalid token validity interval: {exc}") from exc
    custodian = _load_private(custodian_private_key_path)
    evaluator = _load_private(evaluator_private_key_path)
    if _raw_public(custodian) == _raw_public(evaluator):
        raise ReleaseGatewayError("custodian and evaluator signing keys must be distinct")
    payload = {
        "token_version": "tic-test-release-v2", "token_id": token_id,
        "ledger_id": ledger_id, "split_id": split_id,
        "authorization_event_sha256": authorization_event_sha256,
        "split_manifest_sha256": split_manifest_sha256,
        "protocol_version": protocol_version, "inventory_sha256": inventory_sha256,
        "candidate_sha256": candidate_sha256, "custodian_id": custodian_id,
        "evaluator_id": evaluator_id, "issued_at": issued_at, "expires_at": expires_at,
    }
    encoded = _canonical(payload)
    return {
        "payload": payload,
        "custodian_signature": base64.b64encode(custodian.sign(encoded)).decode("ascii"),
        "evaluator_signature": base64.b64encode(evaluator.sign(encoded)).decode("ascii"),
    }


def _verify_token(token, custodian_public_key_path, evaluator_public_key_path, now):
    from cryptography.exceptions import InvalidSignature
    if not isinstance(token, dict) or set(token) != {
        "payload", "custodian_signature", "evaluator_signature"
    }:
        raise ReleaseGatewayError("release token has an invalid structure")
    payload = token["payload"]
    required = {
        "token_version", "token_id", "ledger_id", "split_id",
        "authorization_event_sha256", "split_manifest_sha256", "protocol_version",
        "inventory_sha256", "candidate_sha256", "custodian_id", "evaluator_id",
        "issued_at", "expires_at",
    }
    if not isinstance(payload, dict) or set(payload) != required:
        raise ReleaseGatewayError("release token payload has an invalid structure")
    if payload["token_version"] != "tic-test-release-v2":
        raise ReleaseGatewayError("unsupported release token version")
    if payload["custodian_id"] == payload["evaluator_id"]:
        raise ReleaseGatewayError("custodian and evaluator identities must be distinct")
    custodian = _load_public(custodian_public_key_path)
    evaluator = _load_public(evaluator_public_key_path)
    if custodian.public_bytes_raw() == evaluator.public_bytes_raw():
        raise ReleaseGatewayError("trusted custodian and evaluator keys must be distinct")
    encoded = _canonical(payload)
    try:
        custodian.verify(base64.b64decode(token["custodian_signature"], validate=True), encoded)
        evaluator.verify(base64.b64decode(token["evaluator_signature"], validate=True), encoded)
    except (ValueError, TypeError, InvalidSignature) as exc:
        raise ReleaseGatewayError("dual release-token signature verification failed") from exc
    from datetime import datetime
    try:
        issued = datetime.fromisoformat(payload["issued_at"].replace("Z", "+00:00"))
        expires = datetime.fromisoformat(payload["expires_at"].replace("Z", "+00:00"))
        if issued.tzinfo is None or expires.tzinfo is None or expires <= issued:
            raise ValueError("invalid validity interval")
        if now.tzinfo is None:
            raise ValueError("current time must be timezone-aware")
    except (AttributeError, TypeError, ValueError) as exc:
        raise ReleaseGatewayError(f"invalid release-token timestamps: {exc}") from exc
    if now < issued or now >= expires:
        raise ReleaseGatewayError("release token is not currently valid")
    return payload


def release_inventory(*, token, authorization_event, ledger_id, custodian_public_key_path,
                      evaluator_public_key_path, database_path, split_manifest_path,
                      candidate_path, inventory_path, allowed_root, now=None):
    """Atomically consume a token once, then return verified inventory bytes.

    The resolved inventory, split manifest, and candidate must remain below
    allowed_root. Consumption is recorded before bytes are returned. A failed
    read after consumption is fail-closed and requires a new token.
    """
    from cryptography.exceptions import InvalidSignature
    now = now or datetime.now(timezone.utc)
    payload = _verify_token(token, custodian_public_key_path, evaluator_public_key_path, now)
    if not isinstance(authorization_event, dict) or authorization_event.get("event_type") != "access_authorized":
        raise ReleaseGatewayError("a signed access_authorized preregistration event is required")
    auth_required = {
        "event_type", "sequence", "previous_event_sha256", "custodian_id",
        "evaluator_id", "purpose", "authorized_at", "candidate_sha256",
        "protocol_version", "preregistered_metric_ids", "ledger_id", "split_id",
        "signature",
    }
    if set(authorization_event) != auth_required:
        raise ReleaseGatewayError("authorization event has an invalid structure")
    if (authorization_event["sequence"] != 1
        or authorization_event["previous_event_sha256"] is not None
        or authorization_event["purpose"] != "single_final_test_evaluation"
        or not isinstance(authorization_event["preregistered_metric_ids"], list)
        or not authorization_event["preregistered_metric_ids"]
        or any(not isinstance(metric, str) or not metric.strip()
               for metric in authorization_event["preregistered_metric_ids"])
        or len(set(authorization_event["preregistered_metric_ids"]))
        != len(authorization_event["preregistered_metric_ids"])):
        raise ReleaseGatewayError("authorization event does not satisfy preregistration requirements")
    auth_payload = {k: v for k, v in authorization_event.items() if k != "signature"}
    if _sha(_canonical(authorization_event)) != payload["authorization_event_sha256"]:
        raise ReleaseGatewayError("signed authorization event digest does not match release token")
    custodian_key = _load_public(custodian_public_key_path)
    try:
        custodian_key.verify(base64.b64decode(authorization_event["signature"], validate=True), _canonical(auth_payload))
    except (KeyError, ValueError, TypeError, InvalidSignature) as exc:
        raise ReleaseGatewayError("custodian authorization-event signature verification failed") from exc
    if (ledger_id != payload["ledger_id"] or auth_payload.get("ledger_id") != ledger_id
        or auth_payload.get("split_id") != payload["split_id"]
        or auth_payload.get("custodian_id") != payload["custodian_id"]
        or auth_payload.get("evaluator_id") != payload["evaluator_id"]
        or auth_payload.get("candidate_sha256") != payload["candidate_sha256"]
        or auth_payload.get("protocol_version") != payload["protocol_version"]):
        raise ReleaseGatewayError("release token does not match signed evaluation preregistration")
    try:
        authorized = datetime.fromisoformat(auth_payload["authorized_at"].replace("Z", "+00:00"))
        issued = datetime.fromisoformat(payload["issued_at"].replace("Z", "+00:00"))
        if authorized.tzinfo is None or issued < authorized:
            raise ValueError("token issue time must follow timezone-aware authorization")
    except (KeyError, AttributeError, TypeError, ValueError) as exc:
        raise ReleaseGatewayError(f"invalid preregistration authorization time: {exc}") from exc
    try:
        root = Path(allowed_root).resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ReleaseGatewayError(f"configured release root is unavailable: {exc}") from exc
    if not root.is_dir():
        raise ReleaseGatewayError("configured release root must be a directory")
    split_raw = _read_confined_regular_file(split_manifest_path, root, "split manifest")
    candidate_raw = _read_confined_regular_file(candidate_path, root, "candidate artifact")
    if _sha(split_raw) != payload["split_manifest_sha256"]:
        raise ReleaseGatewayError("frozen split manifest digest mismatch")
    try:
        split = json.loads(split_raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ReleaseGatewayError(f"frozen split manifest is invalid: {exc}") from exc
    if not isinstance(split, dict):
        raise ReleaseGatewayError("frozen split manifest must be a JSON object")
    if split.get("split_id") != payload["split_id"]:
        raise ReleaseGatewayError("frozen split ID does not match release token")
    if _sha(candidate_raw) != payload["candidate_sha256"]:
        raise ReleaseGatewayError("locked candidate artifact digest mismatch")
    raw = _read_confined_regular_file(inventory_path, root, "inventory")
    if _sha(raw) != payload["inventory_sha256"]:
        raise ReleaseGatewayError("frozen test inventory digest mismatch")

    db = sqlite3.connect(str(database_path), timeout=30, isolation_level=None)
    try:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("""CREATE TABLE IF NOT EXISTS consumed_release_tokens (
            token_id TEXT PRIMARY KEY,
            split_id TEXT NOT NULL,
            token_sha256 TEXT NOT NULL UNIQUE,
            consumed_at TEXT NOT NULL
        )""")
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "INSERT INTO consumed_release_tokens VALUES(?,?,?,?)",
            (payload["token_id"], payload["split_id"], _sha(_canonical(token)),
             now.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")),
        )
        db.execute("COMMIT")
    except sqlite3.IntegrityError as exc:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise ReleaseGatewayError("release token has already been consumed") from exc
    except Exception:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise
    finally:
        db.close()
    return raw
