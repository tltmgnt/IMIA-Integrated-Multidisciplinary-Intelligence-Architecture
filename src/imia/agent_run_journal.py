# ruff: noqa: I001
"""Append-only, hash-chained persistence for autonomous agent run records.

The journal detects accidental or unauthorized edits to an existing chain.
It is not a signature, trusted timestamp, identity system, or tamper-proof store.
A single writer per journal path is required.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any


GENESIS = "0" * 64


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _record_hash(sequence: int, previous_hash: str, payload: dict) -> str:
    body = {
        "sequence": sequence,
        "previous_hash": previous_hash,
        "payload": payload,
    }
    return hashlib.sha256(_canonical(body)).hexdigest()


class JournalIntegrityError(ValueError):
    """Raised when a journal is malformed, reordered, or modified."""


class AgentRunJournal:
    """Single-writer JSONL journal for completed or partial agent run snapshots.

    Payloads are JSON-compatible mappings and must contain a nonempty run_id.
    The caller controls the payload schema and must avoid storing secrets.
    """

    def __init__(self, path: str | os.PathLike[str]):
        self.path = Path(path)

    def append(self, payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise TypeError("payload must be an object")
        run_id = payload.get("run_id")
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("payload requires a nonempty run_id")
        # Validate JSON compatibility before touching the journal.
        _canonical(payload)
        existing = self.read_all()
        if any(item["payload"]["run_id"] == run_id for item in existing):
            raise ValueError("run_id already exists in journal")
        previous_hash = existing[-1]["record_hash"] if existing else GENESIS
        sequence = len(existing) + 1
        record = {
            "sequence": sequence,
            "previous_hash": previous_hash,
            "payload": payload,
            "record_hash": _record_hash(sequence, previous_hash, payload),
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(_canonical(record).decode("utf-8") + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        return record

    def read_all(self) -> tuple[dict, ...]:
        if not self.path.exists():
            return ()
        try:
            content = self.path.read_bytes().decode("utf-8")
        except UnicodeDecodeError as exc:
            raise JournalIntegrityError("invalid journal encoding") from exc

        records = []
        previous_hash = GENESIS
        seen_run_ids = set()
        for line_number, line in enumerate(content.splitlines(), start=1):
            try:
                record = json.loads(line)
                if not isinstance(record, dict) or set(record) != {
                    "sequence", "previous_hash", "payload", "record_hash"
                }:
                    raise ValueError("invalid record shape")
                sequence = len(records) + 1
                payload = record["payload"]
                if not isinstance(payload, dict):
                    raise TypeError("payload must be an object")
                run_id = payload.get("run_id")
                if not isinstance(run_id, str) or not run_id.strip():
                    raise ValueError("missing run_id")
                if run_id in seen_run_ids:
                    raise ValueError("duplicate run_id")
                expected = _record_hash(sequence, previous_hash, payload)
                if type(record["sequence"]) is not int or record["sequence"] != sequence:
                    raise ValueError("sequence mismatch")
                if not isinstance(record["previous_hash"], str) or record["previous_hash"] != previous_hash:
                    raise ValueError("previous hash mismatch")
                if not isinstance(record["record_hash"], str) or record["record_hash"] != expected:
                    raise ValueError("record hash mismatch")
            except (json.JSONDecodeError, TypeError, ValueError) as exc:
                raise JournalIntegrityError(
                    f"invalid journal record at line {line_number}: {type(exc).__name__}"
                ) from exc
            records.append(record)
            seen_run_ids.add(run_id)
            previous_hash = expected
        return tuple(records)

    def get(self, run_id: str) -> dict:
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("run_id must be nonempty text")
        for record in self.read_all():
            if record["payload"]["run_id"] == run_id:
                return record["payload"]
        raise KeyError(run_id)
