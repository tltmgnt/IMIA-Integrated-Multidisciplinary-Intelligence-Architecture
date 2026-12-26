"""W27.5 signed append-only trust-anchor reference adapter.

Deploy this SQLite reference backend in a separately administered security
domain from W27.4. SQLite itself is not tamper-proof against its administrator.
"""
from __future__ import annotations
import base64, hashlib, json, re, sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import Any

REQUEST_SCHEMA = "imia.w27-5-anchor-update-request.v1"
RECEIPT_SCHEMA = "imia.w27-5-anchor-receipt.v1"
_HEX = re.compile(r"^[0-9a-f]{64}$")


class TrustAnchorError(ValueError):
    """Malformed, unauthorized, conflicting, or inconsistent anchor operation."""


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise TrustAnchorError(f"non-canonical JSON: {exc}") from exc


def _digest(value: Any, label: str, nullable: bool = False) -> str | None:
    if nullable and value is None:
        return None
    if not isinstance(value, str) or not _HEX.fullmatch(value):
        raise TrustAnchorError(f"{label} must be lowercase SHA-256")
    return value


def _pub_bytes(key: Any) -> bytes:
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError as exc:
        raise TrustAnchorError("Ed25519 requires cryptography") from exc
    if not isinstance(key, Ed25519PublicKey):
        raise TrustAnchorError("key must be Ed25519")
    return key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def _fp(key: Any) -> str:
    return hashlib.sha256(_pub_bytes(key)).hexdigest()


def _private_fp(key: Any) -> str:
    return hashlib.sha256(_pub_bytes(key.public_key())).hexdigest()


def _signed_payload(record: Mapping[str, Any]) -> bytes:
    return _canonical({k: v for k, v in record.items()
                       if k not in {"authorization_signature", "receipt_signature"}})


def create_anchor_update_request(*, request_id: str, root_fingerprint: str,
        expected_sequence: int, expected_snapshot_sha256: str | None,
        next_sequence: int, next_snapshot_sha256: str,
        authorization_private_key: Any) -> dict[str, Any]:
    """Sign a scoped exact-next-head compare-and-swap request."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    except ImportError as exc:
        raise TrustAnchorError("Ed25519 requires cryptography") from exc
    if not isinstance(authorization_private_key, Ed25519PrivateKey):
        raise TrustAnchorError("authorization_private_key must be Ed25519")
    if not isinstance(request_id, str) or not request_id.strip():
        raise TrustAnchorError("request_id must be non-empty")
    _digest(root_fingerprint, "root_fingerprint")
    if isinstance(expected_sequence, bool) or not isinstance(expected_sequence, int) or expected_sequence < 0:
        raise TrustAnchorError("expected_sequence must be a non-negative integer")
    if isinstance(next_sequence, bool) or not isinstance(next_sequence, int) or next_sequence != expected_sequence + 1:
        raise TrustAnchorError("next_sequence must be exactly expected_sequence + 1")
    old = _digest(expected_snapshot_sha256, "expected_snapshot_sha256", nullable=True)
    if (expected_sequence == 0) != (old is None):
        raise TrustAnchorError("expected sequence/digest pair is inconsistent")
    new = _digest(next_snapshot_sha256, "next_snapshot_sha256")
    request = {"schema": REQUEST_SCHEMA, "request_id": request_id,
        "root_fingerprint": root_fingerprint, "expected_sequence": expected_sequence,
        "expected_snapshot_sha256": old, "next_sequence": next_sequence,
        "next_snapshot_sha256": new,
        "authorization_key_fingerprint": _private_fp(authorization_private_key)}
    request["authorization_signature"] = base64.b64encode(
        authorization_private_key.sign(_signed_payload(request))).decode("ascii")
    return request


def _verify_request(request: Mapping[str, Any], key: Any) -> dict[str, Any]:
    try:
        if not isinstance(request, Mapping) or request.get("schema") != REQUEST_SCHEMA:
            raise TrustAnchorError("unsupported request schema")
        if request.get("authorization_key_fingerprint") != _fp(key):
            raise TrustAnchorError("authorization key fingerprint mismatch")
        rid = request.get("request_id")
        if not isinstance(rid, str) or not rid.strip():
            raise TrustAnchorError("request_id must be non-empty")
        root = _digest(request.get("root_fingerprint"), "root_fingerprint")
        oldseq, newseq = request.get("expected_sequence"), request.get("next_sequence")
        if isinstance(oldseq, bool) or not isinstance(oldseq, int) or oldseq < 0:
            raise TrustAnchorError("invalid expected_sequence")
        if isinstance(newseq, bool) or not isinstance(newseq, int) or newseq != oldseq + 1:
            raise TrustAnchorError("invalid next_sequence")
        old = _digest(request.get("expected_snapshot_sha256"), "expected_snapshot_sha256", True)
        if (oldseq == 0) != (old is None):
            raise TrustAnchorError("expected sequence/digest pair is inconsistent")
        new = _digest(request.get("next_snapshot_sha256"), "next_snapshot_sha256")
        encoded = request.get("authorization_signature")
        if not isinstance(encoded, str):
            raise TrustAnchorError("missing authorization signature")
        sig = base64.b64decode(encoded, validate=True)
        if len(sig) != 64:
            raise TrustAnchorError("invalid Ed25519 signature length")
        key.verify(sig, _signed_payload(request))
        return {"request_id": rid, "root_fingerprint": root,
            "expected_sequence": oldseq, "expected_snapshot_sha256": old,
            "next_sequence": newseq, "next_snapshot_sha256": new}
    except TrustAnchorError:
        raise
    except Exception as exc:
        raise TrustAnchorError(f"request authentication failed: {exc}") from exc


def verify_anchor_receipt(*, receipt: Mapping[str, Any], receipt_public_key: Any) -> dict[str, Any]:
    errors, valid = [], False
    try:
        if not isinstance(receipt, Mapping) or receipt.get("schema") != RECEIPT_SCHEMA:
            raise TrustAnchorError("unsupported receipt schema")
        if receipt.get("service_key_fingerprint") != _fp(receipt_public_key):
            raise TrustAnchorError("service key fingerprint mismatch")
        claimed = _digest(receipt.get("receipt_sha256"), "receipt_sha256")
        unsigned = {k: v for k, v in receipt.items()
                    if k not in {"receipt_signature", "receipt_sha256"}}
        if hashlib.sha256(_canonical(unsigned)).hexdigest() != claimed:
            raise TrustAnchorError("receipt digest mismatch")
        signed = dict(unsigned, receipt_sha256=claimed)
        encoded = receipt.get("receipt_signature")
        if not isinstance(encoded, str):
            raise TrustAnchorError("missing receipt signature")
        sig = base64.b64decode(encoded, validate=True)
        if len(sig) != 64:
            raise TrustAnchorError("invalid receipt signature length")
        receipt_public_key.verify(sig, _canonical(signed))
        _digest(receipt.get("root_fingerprint"), "root_fingerprint")
        _digest(receipt.get("next_snapshot_sha256"), "next_snapshot_sha256")
        request_id = receipt.get("request_id")
        if not isinstance(request_id, str) or not request_id.strip():
            raise TrustAnchorError("receipt request_id must be non-empty")
        _digest(receipt.get("request_payload_sha256"), "request_payload_sha256")
        expected_sequence = receipt.get("expected_sequence")
        next_sequence = receipt.get("next_sequence")
        if (
            isinstance(expected_sequence, bool)
            or not isinstance(expected_sequence, int)
            or expected_sequence < 0
        ):
            raise TrustAnchorError("receipt expected_sequence must be a non-negative integer")
        if (
            isinstance(next_sequence, bool)
            or not isinstance(next_sequence, int)
            or next_sequence != expected_sequence + 1
        ):
            raise TrustAnchorError("receipt sequence transition invalid")
        expected_digest = _digest(
            receipt.get("expected_snapshot_sha256"),
            "expected_snapshot_sha256",
            nullable=True,
        )
        if (expected_sequence == 0) != (expected_digest is None):
            raise TrustAnchorError("receipt expected sequence/digest pair is inconsistent")
        _digest(receipt.get("previous_event_sha256"), "previous_event_sha256", nullable=True)
        valid = True
    except Exception as exc:
        errors.append(str(exc) or exc.__class__.__name__)
    return {"valid": valid, "errors": errors,
        "root_fingerprint": receipt.get("root_fingerprint") if isinstance(receipt, Mapping) else None,
        "sequence": receipt.get("next_sequence") if isinstance(receipt, Mapping) else None,
        "snapshot_sha256": receipt.get("next_snapshot_sha256") if isinstance(receipt, Mapping) else None,
        "trusted_timestamp_established": False, "service_identity_authenticated": False}


class SQLiteTrustAnchor:
    """Local reference service; its DB and keys must be separately administered."""
    def __init__(self, *, database: str | Path, authorization_public_key: Any,
                 receipt_private_key: Any):
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        except ImportError as exc:
            raise TrustAnchorError("Ed25519 requires cryptography") from exc
        if not isinstance(receipt_private_key, Ed25519PrivateKey):
            raise TrustAnchorError("receipt_private_key must be Ed25519")
        _pub_bytes(authorization_public_key)
        self.database = str(database)
        if self.database == ":memory:":
            raise TrustAnchorError("filesystem database required")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self.authorization_public_key = authorization_public_key
        self.receipt_private_key = receipt_private_key
        self.service_key_fingerprint = _private_fp(receipt_private_key)
        self._initialize()

    def _connect(self):
        c = sqlite3.connect(self.database, timeout=10, isolation_level=None)
        c.execute("PRAGMA busy_timeout=10000")
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA synchronous=FULL")
        return c

    def _initialize(self):
        c = self._connect()
        try:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS anchor_events(
              event_id INTEGER PRIMARY KEY AUTOINCREMENT,
              request_id TEXT NOT NULL UNIQUE, root_fingerprint TEXT NOT NULL,
              sequence INTEGER NOT NULL, snapshot_sha256 TEXT NOT NULL,
              previous_event_sha256 TEXT, receipt_json TEXT NOT NULL,
              receipt_sha256 TEXT NOT NULL, UNIQUE(root_fingerprint, sequence));
            CREATE TRIGGER IF NOT EXISTS anchor_no_update BEFORE UPDATE ON anchor_events
              BEGIN SELECT RAISE(ABORT, 'append-only trust anchor'); END;
            CREATE TRIGGER IF NOT EXISTS anchor_no_delete BEFORE DELETE ON anchor_events
              BEGIN SELECT RAISE(ABORT, 'append-only trust anchor'); END;
            """)
        finally:
            c.close()

    def read_head(self, *, root_fingerprint: str) -> dict[str, Any]:
        _digest(root_fingerprint, "root_fingerprint")
        c = self._connect()
        try:
            row = c.execute("SELECT sequence,snapshot_sha256,receipt_sha256 FROM anchor_events "
                "WHERE root_fingerprint=? ORDER BY sequence DESC LIMIT 1", (root_fingerprint,)).fetchone()
        finally:
            c.close()
        return {"sequence": 0, "snapshot_sha256": None, "receipt_sha256": None} if row is None else {
            "sequence": row[0], "snapshot_sha256": row[1], "receipt_sha256": row[2]}

    def compare_and_swap(self, *, request: Mapping[str, Any]) -> dict[str, Any]:
        f = _verify_request(request, self.authorization_public_key)
        c = self._connect()
        try:
            c.execute("BEGIN IMMEDIATE")
            prior = c.execute("SELECT receipt_json FROM anchor_events WHERE request_id=?",
                              (f["request_id"],)).fetchone()
            reqhash = hashlib.sha256(_canonical(dict(request))).hexdigest()
            if prior:
                receipt = json.loads(prior[0])
                if receipt["request_payload_sha256"] != reqhash:
                    raise TrustAnchorError("request_id already used for different content")
                c.commit()
                return receipt
            row = c.execute("SELECT sequence,snapshot_sha256,receipt_sha256 FROM anchor_events "
                "WHERE root_fingerprint=? ORDER BY sequence DESC LIMIT 1",
                (f["root_fingerprint"],)).fetchone()
            seq, digest, previous = (0, None, None) if row is None else row
            if (seq, digest) != (f["expected_sequence"], f["expected_snapshot_sha256"]):
                raise TrustAnchorError("compare-and-swap conflict: anchor head changed")
            receipt = {"schema": RECEIPT_SCHEMA, "request_id": f["request_id"],
                "request_payload_sha256": reqhash, "service_key_fingerprint": self.service_key_fingerprint,
                "root_fingerprint": f["root_fingerprint"], "expected_sequence": seq,
                "expected_snapshot_sha256": digest, "next_sequence": f["next_sequence"],
                "next_snapshot_sha256": f["next_snapshot_sha256"], "previous_event_sha256": previous}
            receipt["receipt_sha256"] = hashlib.sha256(_canonical(receipt)).hexdigest()
            receipt["receipt_signature"] = base64.b64encode(
                self.receipt_private_key.sign(_canonical(receipt))).decode("ascii")
            c.execute("INSERT INTO anchor_events(request_id,root_fingerprint,sequence,snapshot_sha256,"
                "previous_event_sha256,receipt_json,receipt_sha256) VALUES(?,?,?,?,?,?,?)",
                (f["request_id"], f["root_fingerprint"], f["next_sequence"],
                 f["next_snapshot_sha256"], previous,
                 json.dumps(receipt, sort_keys=True, separators=(",", ":")), receipt["receipt_sha256"]))
            c.commit()
            return receipt
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()

    def verify_history(self, *, root_fingerprint: str) -> dict[str, Any]:
        _digest(root_fingerprint, "root_fingerprint")
        c = self._connect()
        try:
            rows = c.execute("SELECT sequence,snapshot_sha256,previous_event_sha256,receipt_json,"
                "receipt_sha256 FROM anchor_events WHERE root_fingerprint=? ORDER BY sequence",
                (root_fingerprint,)).fetchall()
        finally:
            c.close()
        errors, previous, previous_snapshot, expected = [], None, None, 1
        for seq, digest, prior, raw, receipt_digest in rows:
            try:
                receipt = json.loads(raw)
                verified = verify_anchor_receipt(receipt=receipt,
                    receipt_public_key=self.receipt_private_key.public_key())
            except (TypeError, ValueError, json.JSONDecodeError):
                errors.append("event receipt JSON is malformed")
                break
            if (
                seq != expected
                or prior != previous
                or not verified["valid"]
                or receipt_digest != receipt.get("receipt_sha256")
                or receipt.get("root_fingerprint") != root_fingerprint
                or receipt.get("expected_sequence") != seq - 1
                or receipt.get("expected_snapshot_sha256") != previous_snapshot
            ):
                errors.append("event sequence, root, predecessor, or signed receipt is invalid")
                break
            if receipt.get("next_sequence") != seq or receipt.get("next_snapshot_sha256") != digest:
                errors.append("event does not match its receipt")
                break
            previous, previous_snapshot, expected = receipt_digest, digest, expected + 1
        c = self._connect()
        try:
            triggers = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
        finally:
            c.close()
        return {"valid": not errors, "errors": errors, "event_count": len(rows),
            "head_sequence": expected - 1 if not errors else None,
            "head_snapshot_sha256": rows[-1][1] if rows and not errors else None,
            "append_only_triggers_present": {"anchor_no_update", "anchor_no_delete"} <= triggers,
            "administrator_tamper_resistance": False}


def pin_from_anchor_receipt(*, receipt: Mapping[str, Any], receipt_public_key: Any,
                            expected_root_fingerprint: str) -> dict[str, Any]:
    result = verify_anchor_receipt(receipt=receipt, receipt_public_key=receipt_public_key)
    if not result["valid"]:
        raise TrustAnchorError("invalid anchor receipt: " + "; ".join(result["errors"]))
    if result["root_fingerprint"] != expected_root_fingerprint:
        raise TrustAnchorError("receipt belongs to another trust root")
    return {"sequence": result["sequence"], "snapshot_sha256": result["snapshot_sha256"]}
