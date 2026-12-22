"""Append-only blocker registry and remediation queue (IMIA Milestone 202).

The registry is an event-sourced persistence format. It never edits or deletes
prior events; snapshots are derived by replaying a digest-chained event stream.
It stores evidence references and signed attestations, but delegates trust and
gate decisions to Milestone 201's external-verifier-backed controller.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable, Mapping

from .dual_pathway_block_unblock_201 import (
    BlockAssessment, RemediationEvidence, UnblockAssessment, assess_unblock,
)
from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS

_SHA = re.compile(r"^[0-9a-f]{64}$")
_EVENT_TYPES = frozenset({
    "BLOCKER_OPENED", "TASK_ASSIGNED", "EVIDENCE_RECORDED",
    "GATE_REASSESSED", "BLOCKER_RESOLVED",
})


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value, name):
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")


@dataclass(frozen=True)
class RegistryEvent:
    sequence: int
    event_id: str
    event_type: str
    problem_id: str
    gate_id: str
    payload: Mapping
    previous_event_sha256: str
    event_sha256: str

    def unsigned_payload(self):
        return {
            "sequence": self.sequence, "event_id": self.event_id,
            "event_type": self.event_type, "problem_id": self.problem_id,
            "gate_id": self.gate_id, "payload": dict(self.payload),
            "previous_event_sha256": self.previous_event_sha256,
        }

    def validate(self, expected_sequence, expected_previous):
        if self.sequence != expected_sequence:
            raise ValueError("registry sequence is not contiguous")
        for name in ("event_id", "event_type", "problem_id", "gate_id"):
            _required(getattr(self, name), name)
        if self.event_type not in _EVENT_TYPES:
            raise ValueError("unsupported registry event type")
        if self.problem_id not in OPEN_PROBLEM_IDS:
            raise ValueError("registry event references a non-open problem")
        if not isinstance(self.payload, Mapping):
            raise ValueError("event payload must be a mapping")
        if self.previous_event_sha256 != expected_previous:
            raise ValueError("event-chain predecessor mismatch")
        _sha(self.event_sha256, "event_sha256")
        if self.event_sha256 != _digest(self.unsigned_payload()):
            raise ValueError("event digest mismatch")


@dataclass(frozen=True)
class RemediationTask:
    task_id: str
    problem_id: str
    gate_id: str
    acceptance_criteria_id: str
    action: str
    assignee: str
    status: str
    opened_event_id: str
    latest_event_id: str


@dataclass(frozen=True)
class RegistrySnapshot:
    events: tuple[RegistryEvent, ...]
    tasks: tuple[RemediationTask, ...]
    active_blocker_count: int
    resolved_blocker_count: int
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


class PersistentBlockerRegistry:
    """Append-only event store; persist export_json() in caller-managed storage."""

    def __init__(self, events: Iterable[RegistryEvent] = ()):
        self._events = list(events)
        self.verify_chain()

    @property
    def events(self):
        return tuple(self._events)

    def verify_chain(self):
        previous = "0" * 64
        seen = set()
        for index, event in enumerate(self._events, start=1):
            if not isinstance(event, RegistryEvent):
                raise ValueError("RegistryEvent records required")
            event.validate(index, previous)
            if event.event_id in seen:
                raise ValueError("duplicate registry event ID")
            seen.add(event.event_id)
            previous = event.event_sha256
        return True

    def append(self, *, event_id, event_type, problem_id, gate_id, payload):
        """Append one immutable event; duplicate IDs and invalid payloads fail closed."""
        _required(event_id, "event_id")
        if any(x.event_id == event_id for x in self._events):
            raise ValueError("duplicate registry event ID")
        if event_type not in _EVENT_TYPES:
            raise ValueError("unsupported registry event type")
        if problem_id not in OPEN_PROBLEM_IDS:
            raise ValueError("only canonical open Millennium problems are eligible")
        _required(gate_id, "gate_id")
        if not isinstance(payload, Mapping):
            raise ValueError("payload must be a mapping")
        previous = self._events[-1].event_sha256 if self._events else "0" * 64
        provisional = RegistryEvent(
            len(self._events) + 1, event_id, event_type, problem_id, gate_id,
            dict(payload), previous, "0" * 64,
        )
        event = RegistryEvent(**{
            **asdict(provisional), "event_sha256": _digest(provisional.unsigned_payload())
        })
        event.validate(len(self._events) + 1, previous)
        self._events.append(event)
        return event

    def open_assessment(self, assessment: BlockAssessment, *, event_prefix):
        if not isinstance(assessment, BlockAssessment):
            raise ValueError("BlockAssessment required")
        _required(event_prefix, "event_prefix")
        created = []
        for blocker in assessment.blockers:
            created.append(self.append(
                event_id=f"{event_prefix}:{blocker.gate_id}:open",
                event_type="BLOCKER_OPENED", problem_id=assessment.problem_id,
                gate_id=blocker.gate_id,
                payload={
                    "acceptance_criteria_id": blocker.acceptance_criteria_id,
                    "remediation_action": blocker.remediation_action,
                },
            ))
        return tuple(created)

    def assign_task(self, *, event_id, problem_id, gate_id, assignee):
        _required(assignee, "assignee")
        current = self.snapshot()
        task = next((x for x in current.tasks
                     if x.problem_id == problem_id and x.gate_id == gate_id), None)
        if task is None or task.status == "RESOLVED":
            raise ValueError("an active blocker task is required")
        return self.append(
            event_id=event_id, event_type="TASK_ASSIGNED",
            problem_id=problem_id, gate_id=gate_id,
            payload={"assignee": assignee, "task_id": task.task_id},
        )

    def record_evidence(self, evidence: RemediationEvidence, *, event_id):
        if not isinstance(evidence, RemediationEvidence):
            raise ValueError("RemediationEvidence required")
        evidence.validate()
        current = self.snapshot()
        task = next((x for x in current.tasks
                     if x.problem_id == evidence.problem_id
                     and x.gate_id == evidence.gate_id), None)
        if task is None or task.status == "RESOLVED":
            raise ValueError("evidence must reference an active remediation task")
        return self.append(
            event_id=event_id, event_type="EVIDENCE_RECORDED",
            problem_id=evidence.problem_id, gate_id=evidence.gate_id,
            payload={"task_id": task.task_id, "evidence": asdict(evidence)},
        )

    def reassess_gate(self, *, event_id, assessment: BlockAssessment,
                      evidence: Iterable[RemediationEvidence],
                      trusted_signature_verifier=None,
                      required_independent_organizations=2):
        """Reassess one problem using the Milestone 201 trust-gated evaluator."""
        if not isinstance(assessment, BlockAssessment):
            raise ValueError("BlockAssessment required")
        stored = self.snapshot()
        active = {x.gate_id for x in stored.tasks
                  if x.problem_id == assessment.problem_id and x.status != "RESOLVED"}
        requested = {x.gate_id for x in assessment.blockers}
        if not requested.issubset(active):
            raise ValueError("assessment contains a blocker without an active registry task")
        rows = tuple(evidence)
        result = assess_unblock(
            assessment, rows,
            trusted_signature_verifier=trusted_signature_verifier,
            required_independent_organizations=required_independent_organizations,
        )
        for gate in assessment.blockers:
            gate_result = next(x for x in result.remediations if x.gate_id == gate.gate_id)
            self.append(
                event_id=f"{event_id}:{gate.gate_id}:reassessed",
                event_type="GATE_REASSESSED", problem_id=assessment.problem_id,
                gate_id=gate.gate_id,
                payload={
                    "decision": gate_result.status,
                    "verified_evidence_ids": list(gate_result.verified_evidence_ids),
                    "verified_organization_count": gate_result.verified_organization_count,
                    "blockers": list(gate_result.blockers),
                },
            )
            if gate_result.status == "REMEDIATION_ACCEPTED":
                self.append(
                    event_id=f"{event_id}:{gate.gate_id}:resolved",
                    event_type="BLOCKER_RESOLVED", problem_id=assessment.problem_id,
                    gate_id=gate.gate_id,
                    payload={
                        "acceptance_criteria_id": gate.acceptance_criteria_id,
                        "verified_evidence_ids": list(gate_result.verified_evidence_ids),
                    },
                )
        return result

    def snapshot(self):
        tasks = {}
        for event in self._events:
            key = (event.problem_id, event.gate_id)
            if event.event_type == "BLOCKER_OPENED":
                if key not in tasks:
                    tasks[key] = {
                        "task_id": f"{event.problem_id}:{event.gate_id}",
                        "problem_id": event.problem_id, "gate_id": event.gate_id,
                        "acceptance_criteria_id": event.payload["acceptance_criteria_id"],
                        "action": event.payload["remediation_action"],
                        "assignee": "", "status": "OPEN",
                        "opened_event_id": event.event_id,
                        "latest_event_id": event.event_id,
                    }
            elif key in tasks:
                task = tasks[key]
                task["latest_event_id"] = event.event_id
                if event.event_type == "TASK_ASSIGNED":
                    task["assignee"] = event.payload["assignee"]
                    if task["status"] != "RESOLVED":
                        task["status"] = "ASSIGNED"
                elif event.event_type == "EVIDENCE_RECORDED":
                    if task["status"] != "RESOLVED":
                        task["status"] = "EVIDENCE_SUBMITTED"
                elif event.event_type == "GATE_REASSESSED":
                    if task["status"] != "RESOLVED":
                        task["status"] = event.payload["decision"]
                elif event.event_type == "BLOCKER_RESOLVED":
                    task["status"] = "RESOLVED"
        rows = tuple(RemediationTask(**x) for x in tasks.values())
        active = sum(x.status != "RESOLVED" for x in rows)
        resolved = len(rows) - active
        payload = {
            "events": [asdict(x) for x in self._events],
            "tasks": [asdict(x) for x in rows],
            "active_blocker_count": active, "resolved_blocker_count": resolved,
            "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
            "claim_state_mutated": False,
        }
        return RegistrySnapshot(tuple(self._events), rows, active, resolved, _digest(payload))

    def export_json(self):
        """Return canonical bytes for caller-managed durable storage."""
        return _canonical({
            "schema_version": 1,
            "events": [asdict(x) for x in self._events],
        })

    @classmethod
    def from_json(cls, data: bytes):
        if not isinstance(data, bytes) or not data:
            raise ValueError("non-empty registry bytes required")
        try:
            raw = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("invalid registry JSON") from exc
        if not isinstance(raw, dict) or raw.get("schema_version") != 1:
            raise ValueError("unsupported registry schema")
        if not isinstance(raw.get("events"), list):
            raise ValueError("registry events array required")
        try:
            events = tuple(RegistryEvent(**item) for item in raw["events"])
        except (TypeError, KeyError) as exc:
            raise ValueError("malformed registry event") from exc
        return cls(events)


def reconcile_six_problem_registry(registries: Mapping[str, PersistentBlockerRegistry]):
    """Return ordered coverage; absent problem registries remain explicitly blocked."""
    if not isinstance(registries, Mapping):
        raise ValueError("registries must be a mapping")
    unknown = set(registries) - set(OPEN_PROBLEM_IDS)
    if unknown:
        raise ValueError("unknown problem registry IDs")
    snapshots = []
    for problem_id in OPEN_PROBLEM_IDS:
        registry = registries.get(problem_id)
        if registry is None:
            snapshots.append((problem_id, 1, 0, "REGISTRY_INPUT_MISSING"))
            continue
        if not isinstance(registry, PersistentBlockerRegistry):
            raise ValueError("PersistentBlockerRegistry required")
        registry.verify_chain()
        snapshot = registry.snapshot()
        snapshots.append((
            problem_id, snapshot.active_blocker_count,
            snapshot.resolved_blocker_count,
            "BLOCKED" if snapshot.active_blocker_count else "NO_REGISTERED_BLOCKERS_NOT_PROOF_ACCEPTANCE",
        ))
    payload = {
        "problem_results": snapshots, "expected_problem_ids": OPEN_PROBLEM_IDS,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    return {
        "problem_results": tuple(snapshots),
        "blocked_problem_count": sum(x[1] > 0 for x in snapshots),
        "resolved_blocker_count": sum(x[2] for x in snapshots),
        "report_sha256": _digest(payload),
        "proof_validity": "NOT_VERIFIED",
        "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
