#!/usr/bin/env python3
"""Reference access controller for one-time TIC held-out inventory release.

This module is a service core, not an HTTP server or identity provider. The
caller must supply a principal established by a trusted authentication layer.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class AccessControlError(ValueError):
    """Raised when held-out access policy or audit validation fails."""


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _time(value, field):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("timezone required")
        return parsed
    except (AttributeError, TypeError, ValueError) as exc:
        raise AccessControlError(f"invalid {field}") from exc


def _db(path):
    db = sqlite3.connect(str(path), timeout=30, isolation_level=None)
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript("""
      CREATE TABLE IF NOT EXISTS heldout_datasets (
        split_id TEXT PRIMARY KEY,
        inventory_relative_path TEXT NOT NULL,
        inventory_sha256 TEXT NOT NULL,
        split_manifest_sha256 TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS consumed_grants (
        grant_id TEXT PRIMARY KEY,
        nonce TEXT NOT NULL UNIQUE,
        split_id TEXT NOT NULL,
        evaluator_id TEXT NOT NULL,
        candidate_sha256 TEXT NOT NULL,
        consumed_at TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS access_audit (
        sequence INTEGER PRIMARY KEY CHECK(sequence > 0),
        event_json TEXT NOT NULL,
        event_sha256 TEXT NOT NULL UNIQUE
      );
      CREATE TRIGGER IF NOT EXISTS access_audit_no_update
      BEFORE UPDATE ON access_audit BEGIN
        SELECT RAISE(ABORT, 'access audit is append-only');
      END;
      CREATE TRIGGER IF NOT EXISTS access_audit_no_delete
      BEFORE DELETE ON access_audit BEGIN
        SELECT RAISE(ABORT, 'access audit is append-only');
      END;
    """)
    return db


def sign_access_grant(payload, custodian_private_key):
    """Sign a grant payload with an Ed25519 custodian key."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    if not isinstance(custodian_private_key, Ed25519PrivateKey):
        raise AccessControlError("custodian key must be Ed25519")
    required = {"grant_id", "nonce", "split_id", "evaluator_id",
                "candidate_sha256", "issued_at", "expires_at"}
    if set(payload) != required:
        raise AccessControlError("grant fields do not match the required schema")
    signed = dict(payload)
    signed["signature"] = base64.b64encode(
        custodian_private_key.sign(_canonical(payload))
    ).decode("ascii")
    return signed


class HeldoutAccessController:
    """Atomic, single-use inventory release controller.

    authenticated_role and authenticated_subject must come from a trusted
    identity provider / mTLS gateway; never copy them from request JSON.
    """

    def __init__(self, database_path, dataset_root, trusted_custodian_public_key,
                 audit_private_key):
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
        try:
            self.custodian_key = serialization.load_pem_public_key(
                Path(trusted_custodian_public_key).read_bytes())
            self.audit_key = serialization.load_pem_private_key(
                Path(audit_private_key).read_bytes(), password=None)
        except (OSError, ValueError, TypeError) as exc:
            raise AccessControlError(f"cannot load access-control keys: {exc}") from exc
        if not isinstance(self.custodian_key, Ed25519PublicKey):
            raise AccessControlError("trusted custodian key must be Ed25519")
        if not isinstance(self.audit_key, Ed25519PrivateKey):
            raise AccessControlError("audit signing key must be Ed25519")
        self.database_path = Path(database_path)
        self.dataset_root = Path(dataset_root).resolve()
        self.dataset_root.mkdir(parents=True, exist_ok=True)

    def register_dataset(self, split_manifest_path, inventory_path,
                         authenticated_role, authenticated_subject):
        """Register a frozen test inventory; custodian-only operation."""
        if authenticated_role != "custodian" or not authenticated_subject:
            raise AccessControlError("dataset registration requires an authenticated custodian")
        manifest_path = Path(split_manifest_path).resolve()
        inventory_file = Path(inventory_path).resolve()
        try:
            manifest_path.relative_to(self.dataset_root)
            relative = inventory_file.relative_to(self.dataset_root)
        except ValueError as exc:
            raise AccessControlError("manifest and inventory must be inside the protected dataset root") from exc
        manifest_raw = manifest_path.read_bytes()
        inventory_raw = inventory_file.read_bytes()
        try:
            manifest = json.loads(manifest_raw.decode("utf-8"))
            records = [json.loads(line) for line in inventory_raw.decode("utf-8").splitlines()]
            split_id = manifest["split_id"]
            test_ids = {item["item_id"] for item in manifest["assignments"] if item["split"] == "test"}
            inventory_ids = [item["item_id"] for item in records]
        except (UnicodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
            raise AccessControlError(f"invalid split or inventory artifact: {exc}") from exc
        if not split_id or not test_ids or len(inventory_ids) != len(set(inventory_ids)) or set(inventory_ids) != test_ids:
            raise AccessControlError("inventory IDs must exactly match the nonempty frozen test split")
        db = _db(self.database_path)
        try:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO heldout_datasets VALUES(?,?,?,?)",
                       (split_id, relative.as_posix(), _sha(inventory_raw), _sha(manifest_raw)))
            db.execute("COMMIT")
        except sqlite3.IntegrityError as exc:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise AccessControlError("split is already registered") from exc
        except Exception:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()
        return {"status": "registered", "split_id": split_id,
                "inventory_sha256": _sha(inventory_raw),
                "split_manifest_sha256": _sha(manifest_raw)}

    def _verify_grant(self, grant, subject):
        from cryptography.exceptions import InvalidSignature
        payload = {key: value for key, value in grant.items() if key != "signature"}
        required = {"grant_id", "nonce", "split_id", "evaluator_id",
                    "candidate_sha256", "issued_at", "expires_at"}
        if set(payload) != required or not all(isinstance(payload[k], str) and payload[k] for k in required):
            raise AccessControlError("grant schema invalid")
        try:
            self.custodian_key.verify(base64.b64decode(grant["signature"], validate=True),
                                      _canonical(payload))
        except (KeyError, ValueError, TypeError, InvalidSignature) as exc:
            raise AccessControlError("custodian grant signature invalid") from exc
        now = datetime.now(timezone.utc)
        issued = _time(payload["issued_at"], "issued_at")
        expires = _time(payload["expires_at"], "expires_at")
        if issued > now or expires <= now or expires <= issued:
            raise AccessControlError("grant is not currently valid")
        if payload["evaluator_id"] != subject:
            raise AccessControlError("grant evaluator does not match authenticated principal")
        if len(payload["candidate_sha256"]) != 64 or any(c not in "0123456789abcdef" for c in payload["candidate_sha256"]):
            raise AccessControlError("candidate digest must be lowercase SHA-256")
        return payload

    def retrieve_inventory(self, grant, authenticated_role, authenticated_subject):
        """Atomically consume a signed grant and return its protected inventory bytes."""
        if authenticated_role != "evaluator" or not authenticated_subject:
            raise AccessControlError("inventory retrieval requires an authenticated evaluator")
        payload = self._verify_grant(grant, authenticated_subject)
        db = _db(self.database_path)
        try:
            db.execute("BEGIN IMMEDIATE")
            dataset = db.execute(
                "SELECT inventory_relative_path,inventory_sha256 FROM heldout_datasets WHERE split_id=?",
                (payload["split_id"],)).fetchone()
            if dataset is None:
                raise AccessControlError("split is not registered")
            relative, expected_hash = dataset
            path = (self.dataset_root / relative).resolve()
            try:
                path.relative_to(self.dataset_root)
            except ValueError as exc:
                raise AccessControlError("registered inventory path escaped protected root") from exc
            raw = path.read_bytes()
            if _sha(raw) != expected_hash:
                raise AccessControlError("protected inventory digest changed after registration")
            consumed_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            db.execute("INSERT INTO consumed_grants VALUES(?,?,?,?,?,?)",
                       (payload["grant_id"], payload["nonce"], payload["split_id"],
                        authenticated_subject, payload["candidate_sha256"], consumed_at))
            previous_row = db.execute(
                "SELECT event_sha256 FROM access_audit ORDER BY sequence DESC LIMIT 1").fetchone()
            sequence = 1 if previous_row is None else db.execute(
                "SELECT MAX(sequence) FROM access_audit").fetchone()[0] + 1
            event = {
                "sequence": sequence, "event_type": "heldout_inventory_released",
                "grant_id": payload["grant_id"], "split_id": payload["split_id"],
                "evaluator_id": authenticated_subject,
                "candidate_sha256": payload["candidate_sha256"],
                "inventory_sha256": expected_hash, "released_at": consumed_at,
                "previous_event_sha256": None if previous_row is None else previous_row[0],
            }
            signed = dict(event)
            signed["signature"] = base64.b64encode(
                self.audit_key.sign(_canonical(event))).decode("ascii")
            event_hash = _sha(_canonical(signed))
            db.execute("INSERT INTO access_audit VALUES(?,?,?)",
                       (sequence, _canonical(signed).decode("utf-8"), event_hash))
            db.execute("COMMIT")
            return raw
        except sqlite3.IntegrityError as exc:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise AccessControlError("grant or nonce has already been consumed") from exc
        except Exception:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def verify_audit(self, trusted_audit_public_key):
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.exceptions import InvalidSignature
        try:
            key = serialization.load_pem_public_key(Path(trusted_audit_public_key).read_bytes())
        except (OSError, ValueError, TypeError) as exc:
            raise AccessControlError(f"cannot load audit public key: {exc}") from exc
        if not isinstance(key, Ed25519PublicKey):
            raise AccessControlError("audit public key must be Ed25519")
        db = _db(self.database_path)
        try:
            rows = db.execute("SELECT sequence,event_json,event_sha256 FROM access_audit ORDER BY sequence").fetchall()
        finally:
            db.close()
        previous = None
        for expected, (sequence, encoded, stored_hash) in enumerate(rows, 1):
            event = json.loads(encoded)
            payload = {k: v for k, v in event.items() if k != "signature"}
            if sequence != expected or payload.get("sequence") != sequence or payload.get("previous_event_sha256") != previous:
                raise AccessControlError("audit sequence or hash chain invalid")
            try:
                key.verify(base64.b64decode(event["signature"], validate=True), _canonical(payload))
            except (KeyError, ValueError, TypeError, InvalidSignature) as exc:
                raise AccessControlError("audit signature invalid") from exc
            digest = _sha(_canonical(event))
            if digest != stored_hash:
                raise AccessControlError("audit entry digest mismatch")
            previous = digest
        return {"validation_status": "valid", "event_count": len(rows),
                "last_event_sha256": previous,
                "externally_anchored": False,
                "limitations": ["Local database administrators can replace the database or drop triggers.",
                               "Export events to independently administered immutable storage for external anchoring."]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, type=Path)
    parser.add_argument("--dataset-root", required=True, type=Path)
    parser.add_argument("--trusted-custodian-public-key", required=True, type=Path)
    parser.add_argument("--audit-private-key", required=True, type=Path)
    parser.add_argument("--audit-public-key", type=Path)
    parser.add_argument("--verify-audit", action="store_true")
    args = parser.parse_args(argv)
    if not args.verify_audit or args.audit_public_key is None:
        parser.error("the CLI currently supports --verify-audit with --audit-public-key; request handling is an embedded service API")
    service = HeldoutAccessController(args.database, args.dataset_root,
                                      args.trusted_custodian_public_key, args.audit_private_key)
    print(json.dumps(service.verify_audit(args.audit_public_key), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
