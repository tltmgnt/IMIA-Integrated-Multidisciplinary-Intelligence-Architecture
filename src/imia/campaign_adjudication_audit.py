"""Persistent, hash-chained audit ledger for adjudication and evidence versions."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import json
import os
from pathlib import Path
import tempfile
from typing import Any

from imia.campaign_evidence_registry import canonical_digest

LEDGER_SCHEMA = "imia.adjudication-ledger.v2"
GENESIS = "0" * 64


@dataclass(frozen=True)
class LedgerValidation:
    valid: bool
    errors: tuple[str, ...]
    event_count: int
    head_digest: str


class AdjudicationLedger:
    """Hash chain with verified disk persistence; hashes do not authenticate actors."""

    def __init__(self):
        self._events: list[dict[str, Any]] = []

    @property
    def events(self) -> tuple[dict[str, Any], ...]:
        return tuple(deepcopy(self._events))

    def _append(self, payload: dict[str, Any]) -> dict[str, Any]:
        previous = self._events[-1]["event_digest"] if self._events else GENESIS
        event = {"sequence": len(self._events) + 1, "previous_digest": previous,
                 **deepcopy(payload)}
        event["event_digest"] = canonical_digest(event)
        self._events.append(event)
        return deepcopy(event)

    @staticmethod
    def _validate_digest(name: str, value: str) -> None:
        if not isinstance(value, str) or len(value) != 64 or any(
            char not in "0123456789abcdef" for char in value.lower()
        ):
            raise ValueError(f"{name} must be a SHA-256 hex digest")

    @staticmethod
    def _validate_versions(evidence_versions: dict[str, str]) -> dict[str, str]:
        if not isinstance(evidence_versions, dict) or not evidence_versions:
            raise ValueError("evidence_versions must be a non-empty evidence-id to SHA-256 map")
        normalized: dict[str, str] = {}
        for evidence_id, digest in evidence_versions.items():
            if not isinstance(evidence_id, str) or not evidence_id.strip():
                raise ValueError("evidence version identifiers must be non-empty strings")
            AdjudicationLedger._validate_digest(f"evidence version for {evidence_id}", digest)
            normalized[evidence_id] = digest.lower()
        return dict(sorted(normalized.items()))

    def append_adjudication(
        self, claim_id: str, reviewer: str, review_digest: str,
        evidence_ids: list[str], gate_digest: str,
        evidence_versions: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        for name, value in (("claim_id", claim_id), ("reviewer", reviewer),
                            ("review_digest", review_digest), ("gate_digest", gate_digest)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(evidence_ids, list) or any(
            not isinstance(item, str) or not item.strip() for item in evidence_ids
        ):
            raise ValueError("evidence_ids must contain non-empty strings")
        if len(set(evidence_ids)) != len(evidence_ids):
            raise ValueError("duplicate evidence identifiers")
        self._validate_digest("review_digest", review_digest)
        self._validate_digest("gate_digest", gate_digest)
        versions = self._validate_versions(evidence_versions) if evidence_versions is not None else None
        if versions is not None and set(versions) != set(evidence_ids):
            raise ValueError("evidence_versions must bind exactly the reviewed evidence_ids")
        return self._append({
            "event_type": "ADJUDICATION_RECORDED", "claim_id": claim_id,
            "reviewer": reviewer, "reviewer_identity_authenticated": False,
            "review_digest": review_digest, "gate_digest": gate_digest,
            "evidence_ids": sorted(evidence_ids),
            "evidence_digest": canonical_digest(sorted(evidence_ids)),
            "evidence_versions": versions,
            "evidence_version_digest": canonical_digest(versions) if versions is not None else None,
            "from_state": "PROPOSED", "to_state": "UNDER_REVIEW",
            "theorem_verified": False,
        })

    def append_evidence_change(
        self, claim_id: str, evidence_versions: dict[str, str], reason: str,
    ) -> dict[str, Any]:
        if not isinstance(claim_id, str) or not claim_id.strip():
            raise ValueError("claim_id is required")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason is required")
        versions = self._validate_versions(evidence_versions)
        return self._append({
            "event_type": "EVIDENCE_VERSION_CHANGED", "claim_id": claim_id,
            "evidence_versions": versions,
            "evidence_version_digest": canonical_digest(versions),
            "reason": reason, "re_adjudication_required": True,
        })

    def latest_adjudication(self, claim_id: str) -> dict[str, Any] | None:
        for event in reversed(self._events):
            if isinstance(event, dict) and event.get("claim_id") == claim_id and event.get(
                "event_type"
            ) == "ADJUDICATION_RECORDED":
                return deepcopy(event)
        return None

    def verify(self) -> LedgerValidation:
        errors: list[str] = []
        previous = GENESIS
        for index, event in enumerate(self._events, start=1):
            if not isinstance(event, dict):
                errors.append(f"event {index}: event must be an object")
                previous = ""
                continue
            if event.get("sequence") != index:
                errors.append(f"event {index}: sequence mismatch")
            if event.get("previous_digest") != previous:
                errors.append(f"event {index}: previous digest mismatch")
            supplied = event.get("event_digest")
            payload = {key: value for key, value in event.items() if key != "event_digest"}
            try:
                actual = canonical_digest(payload)
            except (TypeError, ValueError):
                errors.append(f"event {index}: non-canonical event payload")
                actual = None
            if supplied != actual:
                errors.append(f"event {index}: event digest mismatch")
            if event.get("event_type") not in {"ADJUDICATION_RECORDED", "EVIDENCE_VERSION_CHANGED"}:
                errors.append(f"event {index}: unsupported event type")
            previous = supplied if isinstance(supplied, str) else ""
        head = self._events[-1].get("event_digest", GENESIS) if (
            self._events and isinstance(self._events[-1], dict)
        ) else GENESIS
        return LedgerValidation(not errors, tuple(errors), len(self._events), head)

    def to_dict(self) -> dict[str, Any]:
        return {"schema": LEDGER_SCHEMA, "events": deepcopy(self._events)}

    def save(self, path: str | Path) -> dict[str, Any]:
        """Atomically persist a verified snapshot; caller controls access/backup."""
        validation = self.verify()
        if not validation.valid:
            raise ValueError("refusing to persist invalid ledger: " + "; ".join(validation.errors))
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"), allow_nan=False)
        fd, temp_name = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp", dir=str(target.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, target)
        except Exception:
            try:
                os.unlink(temp_name)
            except FileNotFoundError:
                pass
            raise
        return {"path": str(target), "event_count": validation.event_count,
                "head_digest": validation.head_digest, "verified": True}

    @classmethod
    def load(cls, path: str | Path) -> "AdjudicationLedger":
        """Load a snapshot and reject it unless the entire hash chain verifies."""
        with Path(path).open("r", encoding="utf-8") as stream:
            data = json.load(stream)
        result = cls.from_dict_unchecked(data)
        validation = result.verify()
        if not validation.valid:
            raise ValueError("invalid persisted ledger: " + "; ".join(validation.errors))
        return result

    @classmethod
    def from_dict_unchecked(cls, data: dict[str, Any]) -> "AdjudicationLedger":
        """Load untrusted data for explicit subsequent verify(); never auto-trust."""
        if not isinstance(data, dict) or data.get("schema") != LEDGER_SCHEMA:
            raise ValueError("unsupported adjudication ledger schema")
        if not isinstance(data.get("events"), list):
            raise ValueError("ledger events must be a list")
        result = cls()
        result._events = deepcopy(data["events"])
        return result
