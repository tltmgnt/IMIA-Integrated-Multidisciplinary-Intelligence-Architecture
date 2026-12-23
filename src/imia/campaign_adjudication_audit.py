"""Hash-chained audit ledger for expert adjudication decisions."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from imia.campaign_evidence_registry import canonical_digest

LEDGER_SCHEMA = "imia.adjudication-ledger.v1"
GENESIS = "0" * 64


@dataclass(frozen=True)
class LedgerValidation:
    valid: bool
    errors: tuple[str, ...]
    event_count: int
    head_digest: str


class AdjudicationLedger:
    """Append-only hash chain; it detects edits but does not authenticate actors."""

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

    def append_adjudication(
        self, claim_id: str, reviewer: str, review_digest: str,
        evidence_ids: list[str], gate_digest: str,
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
        for name, value in (("review_digest", review_digest), ("gate_digest", gate_digest)):
            if len(value) != 64 or any(char not in "0123456789abcdef" for char in value.lower()):
                raise ValueError(f"{name} must be a SHA-256 hex digest")
        return self._append({
            "event_type": "ADJUDICATION_RECORDED", "claim_id": claim_id,
            "reviewer": reviewer, "reviewer_identity_authenticated": False,
            "review_digest": review_digest, "gate_digest": gate_digest,
            "evidence_ids": sorted(evidence_ids),
            "evidence_digest": canonical_digest(sorted(evidence_ids)),
            "from_state": "PROPOSED", "to_state": "UNDER_REVIEW",
            "theorem_verified": False,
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
            previous = supplied if isinstance(supplied, str) else ""
        head = self._events[-1].get("event_digest", GENESIS) if (
            self._events and isinstance(self._events[-1], dict)
        ) else GENESIS
        return LedgerValidation(not errors, tuple(errors), len(self._events), head)

    def to_dict(self) -> dict[str, Any]:
        return {"schema": LEDGER_SCHEMA, "events": deepcopy(self._events)}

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
