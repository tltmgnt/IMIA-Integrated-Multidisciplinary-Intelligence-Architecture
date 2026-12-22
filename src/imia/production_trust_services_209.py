"""Production-oriented cryptographic and durable trust services (Milestone 209).

Uses SQLite for transactional local persistence and the optional cryptography
package for Ed25519 verification. Deployments must protect database files,
backups, OS credentials, and key material. This module does not establish
institutional identity or custody private signing keys.
"""
from __future__ import annotations

import base64
import hashlib
import json
import sqlite3
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from .institutional_trust_registry_208 import (
    RegistryEvent, canonical_bytes, _sha,
)

GENESIS = "0" * 64


def _connect(path: str, timeout: float = 10.0) -> sqlite3.Connection:
    if not isinstance(path, str) or not path.strip():
        raise ValueError("database path is required")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ValueError("timeout must be positive")
    conn = sqlite3.connect(path, timeout=float(timeout), isolation_level=None)
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=%d" % int(timeout * 1000))
    return conn


@dataclass(frozen=True)
class DurableStoreHealth:
    available: bool
    component: str
    detail: str


class SQLiteRegistryEventStore:
    """Durable append-only registry event log with atomic compare-and-append.

    The database head is transactionally protected against concurrent writers.
    For tamper evidence against a database administrator or filesystem attacker,
    deployments must externally checkpoint/protect the returned head digest.
    """
    def __init__(self, database_path: str, timeout: float = 10.0):
        self.database_path, self.timeout = database_path, timeout
        with _connect(database_path, timeout) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("""CREATE TABLE IF NOT EXISTS registry_events (
                sequence INTEGER PRIMARY KEY,
                event_id TEXT NOT NULL UNIQUE,
                event_sha256 TEXT NOT NULL UNIQUE,
                previous_event_sha256 TEXT NOT NULL,
                event_json BLOB NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS registry_head (
                singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                sequence INTEGER NOT NULL,
                event_sha256 TEXT NOT NULL
            )""")
            db.execute("INSERT OR IGNORE INTO registry_head VALUES (1,0,?)", (GENESIS,))

    def head(self) -> tuple[int, str]:
        with _connect(self.database_path, self.timeout) as db:
            row = db.execute("SELECT sequence,event_sha256 FROM registry_head WHERE singleton=1").fetchone()
            if row is None:
                raise RuntimeError("registry head missing")
            return int(row[0]), str(row[1])

    def append_event(self, event: RegistryEvent, expected_head_sha256: str) -> bool:
        event.validate()
        _sha(expected_head_sha256, "expected_head_sha256") if expected_head_sha256 != GENESIS else None
        if event.previous_event_sha256 != expected_head_sha256:
            return False
        try:
            with _connect(self.database_path, self.timeout) as db:
                db.execute("BEGIN IMMEDIATE")
                row = db.execute("SELECT sequence,event_sha256 FROM registry_head WHERE singleton=1").fetchone()
                if row is None or row[1] != expected_head_sha256 or event.sequence != int(row[0]) + 1:
                    db.execute("ROLLBACK")
                    return False
                payload = canonical_bytes(event.unsigned_payload() | {"event_sha256": event.event_sha256})
                db.execute("INSERT INTO registry_events VALUES (?,?,?,?,?)",
                    (event.sequence, event.event_id, event.event_sha256,
                     event.previous_event_sha256, payload))
                db.execute("UPDATE registry_head SET sequence=?,event_sha256=? WHERE singleton=1",
                    (event.sequence, event.event_sha256))
                db.execute("COMMIT")
                return True
        except sqlite3.IntegrityError:
            return False
        except sqlite3.Error:
            return False

    def read_events(self, after_sequence: int = 0, limit: int = 1000) -> tuple[bytes, ...]:
        if isinstance(after_sequence, bool) or not isinstance(after_sequence, int) or after_sequence < 0:
            raise ValueError("after_sequence must be non-negative")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10000:
            raise ValueError("limit must be between 1 and 10000")
        with _connect(self.database_path, self.timeout) as db:
            rows = db.execute("SELECT event_json FROM registry_events WHERE sequence>? ORDER BY sequence LIMIT ?",
                              (after_sequence, limit)).fetchall()
        return tuple(bytes(row[0]) for row in rows)

    def verify_chain(self) -> bool:
        sequence, previous = 0, GENESIS
        while True:
            batch = self.read_events(after_sequence=sequence, limit=10000)
            if not batch:
                break
            for raw in batch:
                try:
                    row = json.loads(raw.decode("utf-8"))
                    if row["sequence"] != sequence + 1 or row["previous_event_sha256"] != previous:
                        return False
                    unsigned = {k: v for k, v in row.items() if k != "event_sha256"}
                    calculated = hashlib.sha256(canonical_bytes(unsigned)).hexdigest()
                    if calculated != row["event_sha256"]:
                        return False
                    previous, sequence = calculated, row["sequence"]
                except (ValueError, KeyError, TypeError, UnicodeDecodeError):
                    return False
        head_sequence, head_digest = self.head()
        return sequence == head_sequence and previous == head_digest


class SQLiteNonceStore:
    """Durable atomic one-time nonce store; entries are intentionally not expired."""
    def __init__(self, database_path: str, timeout: float = 10.0):
        self.database_path, self.timeout = database_path, timeout
        with _connect(database_path, timeout) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("""CREATE TABLE IF NOT EXISTS consumed_nonces (
                authority_id TEXT NOT NULL,
                nonce TEXT NOT NULL,
                consumed_at_utc TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(authority_id, nonce)
            )""")

    def consume(self, authority_id: str, nonce: str) -> bool:
        if not isinstance(authority_id, str) or not authority_id.strip():
            raise ValueError("authority_id is required")
        if not isinstance(nonce, str) or not nonce.strip():
            raise ValueError("nonce is required")
        try:
            with _connect(self.database_path, self.timeout) as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("INSERT INTO consumed_nonces(authority_id,nonce) VALUES (?,?)",
                           (authority_id, nonce))
                db.execute("COMMIT")
                return True
        except sqlite3.IntegrityError:
            return False
        except sqlite3.Error:
            return False

    def contains(self, authority_id: str, nonce: str) -> bool:
        with _connect(self.database_path, self.timeout) as db:
            row = db.execute("SELECT 1 FROM consumed_nonces WHERE authority_id=? AND nonce=?",
                             (authority_id, nonce)).fetchone()
        return row is not None


class Ed25519SignatureVerifier:
    """Verify base64 Ed25519 signatures against registered PEM public keys.

    Public key digest is SHA-256 over DER SubjectPublicKeyInfo bytes. The
    registry's SigningKeyRecord digest must be checked at registration time.
    """
    def __init__(self, public_keys_pem: Mapping[str, bytes | str],
                 expected_public_key_sha256: Mapping[str, str] | None = None):
        self._keys = dict(public_keys_pem)
        self._expected = dict(expected_public_key_sha256 or {})
        if not self._keys:
            raise ValueError("at least one public key is required")

    def verify(self, key_id: str, message: bytes, signature_b64: str) -> bool:
        pem = self._keys.get(key_id)
        if pem is None or not isinstance(message, bytes) or not isinstance(signature_b64, str):
            return False
        try:
            from cryptography.hazmat.primitives import serialization
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            key = serialization.load_pem_public_key(pem.encode("ascii") if isinstance(pem, str) else pem)
            if not isinstance(key, Ed25519PublicKey):
                return False
            der = key.public_bytes(serialization.Encoding.DER,
                                   serialization.PublicFormat.SubjectPublicKeyInfo)
            expected = self._expected.get(key_id)
            if expected is not None and hashlib.sha256(der).hexdigest() != expected:
                return False
            signature = base64.b64decode(signature_b64, validate=True)
            key.verify(signature, message)
            return True
        except ImportError as exc:
            raise RuntimeError("install imia-omega[trust] for Ed25519 verification") from exc
        except Exception:
            return False


@dataclass(frozen=True)
class TrustServiceBundle:
    registry_events: SQLiteRegistryEventStore
    replay_protection: SQLiteNonceStore
    signature_verifier: Ed25519SignatureVerifier

    def verify_signature(self, key_id: str, message: bytes, signature: str) -> bool:
        return self.signature_verifier.verify(key_id, message, signature)

    def consume_nonce(self, authority_id: str, nonce: str) -> bool:
        return self.replay_protection.consume(authority_id, nonce)


def public_key_sha256(public_key_pem: bytes | str) -> str:
    """Return the registry-compatible SHA-256 of DER SubjectPublicKeyInfo."""
    try:
        from cryptography.hazmat.primitives import serialization
        key = serialization.load_pem_public_key(
            public_key_pem.encode("ascii") if isinstance(public_key_pem, str) else public_key_pem)
        der = key.public_bytes(serialization.Encoding.DER,
                               serialization.PublicFormat.SubjectPublicKeyInfo)
        return hashlib.sha256(der).hexdigest()
    except ImportError as exc:
        raise RuntimeError("install imia-omega[trust] for key parsing") from exc


def gateway_trust_callbacks(bundle: TrustServiceBundle):
    """Return signature-verifier and nonce-consumer callbacks for Milestone 207."""
    if not isinstance(bundle, TrustServiceBundle):
        raise TypeError("TrustServiceBundle required")
    return bundle.verify_signature, bundle.consume_nonce
