"""M58: SQLite-backed append-only scientific claim and decision ledger.

The hash chain detects accidental or unsophisticated alteration of stored
history. It is not a signature, trusted timestamp, or defense against an actor
who can rewrite the database and recompute the entire chain. Export and anchor
the final event hash independently when stronger tamper evidence is required.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import sqlite3
from pathlib import Path

from m55_attestation import Run
from m56_reproduction_review import Review
from m57_claim_lifecycle import Claim, Registry


_GENESIS = "0" * 64


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def _event_hash(sequence, kind, payload_json, previous_hash):
    material = _canonical({
        "sequence": sequence,
        "kind": kind,
        "payload": json.loads(payload_json),
        "previous_hash": previous_hash,
    }).encode("utf-8")
    return hashlib.sha256(material).hexdigest()


def _encode_evidence(manifest, runs, review):
    if not isinstance(runs, (list, tuple)):
        raise ValueError("runs must be a list or tuple")
    if not all(isinstance(run, Run) for run in runs):
        raise ValueError("invalid run record")
    if review is not None and not isinstance(review, Review):
        raise ValueError("invalid review record")
    return {
        "manifest": manifest,
        "runs": [asdict(run) for run in runs],
        "review": asdict(review) if review is not None else None,
    }


def _apply(registry, kind, payload):
    if kind == "register":
        registry.register(Claim(payload["id"], payload["manifest"],
                                tuple(payload["dependencies"])))
    elif kind == "submit":
        data = payload["evidence"]
        runs = [Run(**item) for item in data["runs"]]
        review = Review(**data["review"]) if data["review"] is not None else None
        registry.submit(payload["id"], data["manifest"], runs, review)
    elif kind == "revoke":
        registry.revoke(payload["identifier"])
    else:
        raise ValueError("unknown ledger event")


class LedgerIntegrityError(ValueError):
    """Raised when the event sequence or its hash chain is inconsistent."""


class PersistentRegistry:
    """Durable facade over the M57 lifecycle registry.

    Each public mutation is a single append-only event. State is reconstructed
    from the event stream on open; no mutable status snapshot is authoritative.
    """

    def __init__(self, path):
        self.path = str(Path(path))
        self._db = sqlite3.connect(self.path)
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS events (
                sequence INTEGER PRIMARY KEY,
                kind TEXT NOT NULL,
                payload TEXT NOT NULL,
                previous_hash TEXT NOT NULL,
                event_hash TEXT NOT NULL UNIQUE
            )
        """)
        self._db.executescript("""
            CREATE TRIGGER IF NOT EXISTS events_no_update
            BEFORE UPDATE ON events BEGIN
                SELECT RAISE(ABORT, 'event ledger is append-only');
            END;
            CREATE TRIGGER IF NOT EXISTS events_no_delete
            BEFORE DELETE ON events BEGIN
                SELECT RAISE(ABORT, 'event ledger is append-only');
            END;
        """)
        self._db.commit()
        self._registry = self._reconstruct()

    def close(self):
        self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def _verified_events(self):
        rows = self._db.execute(
            "SELECT sequence, kind, payload, previous_hash, event_hash "
            "FROM events ORDER BY sequence"
        ).fetchall()
        previous = _GENESIS
        events = []
        for expected, row in enumerate(rows, start=1):
            sequence, kind, payload_json, previous_hash, stored_hash = row
            if sequence != expected:
                raise LedgerIntegrityError("event sequence has a gap")
            if previous_hash != previous:
                raise LedgerIntegrityError("previous-event hash mismatch")
            try:
                payload = json.loads(payload_json)
                if _canonical(payload) != payload_json:
                    raise LedgerIntegrityError("event payload is not canonical JSON")
                calculated = _event_hash(sequence, kind, payload_json, previous_hash)
            except (TypeError, ValueError, json.JSONDecodeError) as exc:
                if isinstance(exc, LedgerIntegrityError):
                    raise
                raise LedgerIntegrityError("event payload is invalid") from exc
            if calculated != stored_hash:
                raise LedgerIntegrityError("event hash mismatch")
            events.append((kind, payload))
            previous = stored_hash
        return events

    def _reconstruct(self):
        registry = Registry()
        for kind, payload in self._verified_events():
            try:
                _apply(registry, kind, payload)
            except (KeyError, TypeError, ValueError) as exc:
                raise LedgerIntegrityError("event stream cannot be replayed") from exc
        return registry

    def _append(self, kind, payload):
        payload_json = _canonical(payload)
        try:
            with self._db:
                row = self._db.execute(
                    "SELECT sequence, event_hash FROM events ORDER BY sequence DESC LIMIT 1"
                ).fetchone()
                sequence = row[0] + 1 if row else 1
                previous_hash = row[1] if row else _GENESIS
                event_hash = _event_hash(sequence, kind, payload_json, previous_hash)
                # Validate the complete candidate state before committing its event.
                candidate = self._reconstruct()
                _apply(candidate, kind, payload)
                self._db.execute(
                    "INSERT INTO events(sequence, kind, payload, previous_hash, event_hash) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (sequence, kind, payload_json, previous_hash, event_hash),
                )
            self._registry = candidate
        except sqlite3.Error:
            raise

    def register(self, claim):
        if not isinstance(claim, Claim):
            raise ValueError("invalid claim")
        self._append("register", {
            "id": claim.id, "manifest": claim.manifest,
            "dependencies": list(claim.dependencies),
        })

    def submit(self, claim_id, manifest, runs, review):
        self._append("submit", {
            "id": claim_id,
            "evidence": _encode_evidence(manifest, runs, review),
        })

    def revoke(self, identifier):
        self._append("revoke", {"identifier": identifier})

    def status(self, claim_id):
        return self._registry.status(claim_id)

    def history(self, claim_id):
        return self._registry.history(claim_id)

    def event_count(self):
        return self._db.execute("SELECT COUNT(*) FROM events").fetchone()[0]

    def head_hash(self):
        row = self._db.execute(
            "SELECT event_hash FROM events ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        return row[0] if row else _GENESIS

    def verify(self):
        self._verified_events()
        return True
