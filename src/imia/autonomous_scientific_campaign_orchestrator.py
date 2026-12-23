"""Governed, adapter-neutral orchestration for scientific research campaigns.

This module records workflow state. It does not execute experiments, authenticate
artifacts, infer scientific truth, or promote claims automatically.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from hashlib import sha256
import json
from typing import Dict, Iterable, Optional, Tuple


class CampaignState(str, Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class TaskKind(str, Enum):
    RESEARCH_QUESTION = "RESEARCH_QUESTION"
    HYPOTHESIS = "HYPOTHESIS"
    THEORY = "THEORY"
    PREDICTION = "PREDICTION"
    EXPERIMENT = "EXPERIMENT"
    OBSERVATION = "OBSERVATION"
    REPLICATION = "REPLICATION"
    ANOMALY_INVESTIGATION = "ANOMALY_INVESTIGATION"
    EVIDENCE_RECONCILIATION = "EVIDENCE_RECONCILIATION"
    CLAIM_DECISION = "CLAIM_DECISION"


class TaskState(str, Enum):
    PLANNED = "PLANNED"
    READY = "READY"
    RUNNING = "RUNNING"
    BLOCKED = "BLOCKED"
    AWAITING_REVIEW = "AWAITING_REVIEW"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass(frozen=True)
class ArtifactReference:
    artifact_id: str
    digest: str
    provenance_ref: str
    media_type: str = "application/octet-stream"

    def validate(self) -> None:
        if not self.artifact_id.strip() or not self.provenance_ref.strip():
            raise ValueError("artifact_id and provenance_ref are required")
        if len(self.digest) != 64 or any(c not in "0123456789abcdef" for c in self.digest):
            raise ValueError("digest must be a lowercase SHA-256 hex digest")


@dataclass(frozen=True)
class TaskSpec:
    task_id: str
    kind: TaskKind
    dependencies: Tuple[str, ...]
    external_execution_required: bool = False
    human_review_required: bool = False


@dataclass
class TaskRecord:
    spec: TaskSpec
    state: TaskState = TaskState.PLANNED
    artifact: Optional[ArtifactReference] = None
    failure_reason: Optional[str] = None
    notes: str = ""


@dataclass(frozen=True)
class AuditEvent:
    sequence: int
    action: str
    task_id: Optional[str]
    details_digest: str
    previous_hash: str
    event_hash: str


@dataclass
class Campaign:
    campaign_id: str
    research_question: str
    state: CampaignState
    tasks: Dict[str, TaskRecord]
    audit: list[AuditEvent] = field(default_factory=list)


PIPELINE: Tuple[Tuple[TaskKind, Tuple[str, ...], bool, bool], ...] = (
    (TaskKind.RESEARCH_QUESTION, (), False, False),
    (TaskKind.HYPOTHESIS, ("research_question",), False, False),
    (TaskKind.THEORY, ("hypothesis",), False, False),
    (TaskKind.PREDICTION, ("theory",), False, False),
    (TaskKind.EXPERIMENT, ("prediction",), True, False),
    (TaskKind.OBSERVATION, ("experiment",), True, False),
    (TaskKind.REPLICATION, ("observation",), True, False),
    (TaskKind.ANOMALY_INVESTIGATION, ("replication",), False, False),
    (TaskKind.EVIDENCE_RECONCILIATION, ("anomaly_investigation",), False, True),
    (TaskKind.CLAIM_DECISION, ("evidence_reconciliation",), False, True),
)


def _digest(value: object) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()
    return sha256(encoded).hexdigest()


class ScientificCampaignOrchestrator:
    """In-memory workflow ledger with explicit, evidence-bound state transitions."""

    def __init__(self) -> None:
        self._campaigns: Dict[str, Campaign] = {}

    def create_campaign(self, campaign_id: str, research_question: str) -> Campaign:
        if not campaign_id.strip() or not research_question.strip():
            raise ValueError("campaign_id and research_question are required")
        if campaign_id in self._campaigns:
            raise ValueError("campaign_id already exists")
        ids = [kind.name.lower() for kind, _, _, _ in PIPELINE]
        tasks: Dict[str, TaskRecord] = {}
        for kind, deps, external, review in PIPELINE:
            task_id = kind.name.lower()
            tasks[task_id] = TaskRecord(TaskSpec(
                task_id, kind, tuple(deps), external, review
            ))
        campaign = Campaign(campaign_id, research_question, CampaignState.DRAFT, tasks)
        self._campaigns[campaign_id] = campaign
        self._record(campaign, "CAMPAIGN_CREATED", None, {
            "campaign_id": campaign_id, "question_digest": _digest(research_question),
            "task_ids": ids,
        })
        self._refresh_ready(campaign)
        return campaign

    def get_campaign(self, campaign_id: str) -> Campaign:
        try:
            return self._campaigns[campaign_id]
        except KeyError as exc:
            raise KeyError("unknown campaign") from exc

    def start_campaign(self, campaign_id: str) -> Campaign:
        campaign = self.get_campaign(campaign_id)
        if campaign.state != CampaignState.DRAFT:
            raise ValueError("only a draft campaign can be started")
        campaign.state = CampaignState.ACTIVE
        self._record(campaign, "CAMPAIGN_STARTED", None, {})
        self._refresh_ready(campaign)
        return campaign

    def pause_campaign(self, campaign_id: str) -> Campaign:
        campaign = self.get_campaign(campaign_id)
        if campaign.state != CampaignState.ACTIVE:
            raise ValueError("only an active campaign can be paused")
        campaign.state = CampaignState.PAUSED
        self._record(campaign, "CAMPAIGN_PAUSED", None, {})
        return campaign

    def resume_campaign(self, campaign_id: str) -> Campaign:
        campaign = self.get_campaign(campaign_id)
        if campaign.state != CampaignState.PAUSED:
            raise ValueError("only a paused campaign can be resumed")
        campaign.state = CampaignState.ACTIVE
        self._record(campaign, "CAMPAIGN_RESUMED", None, {})
        self._refresh_ready(campaign)
        return campaign

    def start_task(self, campaign_id: str, task_id: str) -> TaskRecord:
        campaign = self._active(campaign_id)
        task = self._task(campaign, task_id)
        self._refresh_ready(campaign)
        if task.state != TaskState.READY:
            raise ValueError("task is not ready; dependencies must be completed")
        task.state = TaskState.RUNNING
        self._record(campaign, "TASK_STARTED", task_id, {
            "external_execution_required": task.spec.external_execution_required
        })
        return task

    def complete_task(
        self, campaign_id: str, task_id: str, artifact: ArtifactReference,
        notes: str = ""
    ) -> TaskRecord:
        campaign = self._active(campaign_id)
        task = self._task(campaign, task_id)
        if task.state != TaskState.RUNNING:
            raise ValueError("only a running task can be completed")
        self._assert_dependencies_complete(campaign, task)
        artifact.validate()
        task.artifact = artifact
        task.notes = notes
        if task.spec.human_review_required:
            task.state = TaskState.AWAITING_REVIEW
        else:
            task.state = TaskState.COMPLETED
        self._record(campaign, "TASK_SUBMITTED_FOR_REVIEW" if task.state == TaskState.AWAITING_REVIEW
                     else "TASK_COMPLETED", task_id, {
            "artifact_digest": artifact.digest, "provenance_ref": artifact.provenance_ref,
            "notes_digest": _digest(notes),
        })
        self._refresh_ready(campaign)
        self._refresh_campaign_terminal(campaign)
        return task

    def approve_task(self, campaign_id: str, task_id: str, reviewer_id: str,
                     decision_ref: str) -> TaskRecord:
        campaign = self._active(campaign_id)
        task = self._task(campaign, task_id)
        if task.state != TaskState.AWAITING_REVIEW:
            raise ValueError("task is not awaiting review")
        if not reviewer_id.strip() or not decision_ref.strip():
            raise ValueError("reviewer_id and decision_ref are required")
        task.state = TaskState.COMPLETED
        self._record(campaign, "TASK_REVIEW_APPROVED", task_id, {
            "reviewer_id": reviewer_id, "decision_ref": decision_ref,
        })
        self._refresh_ready(campaign)
        self._refresh_campaign_terminal(campaign)
        return task

    def reject_task(self, campaign_id: str, task_id: str, reviewer_id: str,
                    decision_ref: str, reason: str) -> TaskRecord:
        campaign = self._active(campaign_id)
        task = self._task(campaign, task_id)
        if task.state != TaskState.AWAITING_REVIEW:
            raise ValueError("task is not awaiting review")
        if not all(x.strip() for x in (reviewer_id, decision_ref, reason)):
            raise ValueError("reviewer, decision reference, and reason are required")
        task.state = TaskState.BLOCKED
        task.notes = reason
        self._record(campaign, "TASK_REVIEW_REJECTED", task_id, {
            "reviewer_id": reviewer_id, "decision_ref": decision_ref,
            "reason_digest": _digest(reason),
        })
        return task

    def fail_task(self, campaign_id: str, task_id: str, reason: str) -> TaskRecord:
        campaign = self._active(campaign_id)
        task = self._task(campaign, task_id)
        if task.state != TaskState.RUNNING or not reason.strip():
            raise ValueError("a running task and non-empty failure reason are required")
        task.state = TaskState.FAILED
        task.failure_reason = reason
        self._record(campaign, "TASK_FAILED", task_id, {"reason_digest": _digest(reason)})
        campaign.state = CampaignState.FAILED
        self._record(campaign, "CAMPAIGN_FAILED", None, {"failed_task": task_id})
        return task

    def audit_is_valid(self, campaign_id: str) -> bool:
        events = self.get_campaign(campaign_id).audit
        previous = "0" * 64
        for index, event in enumerate(events):
            if event.sequence != index or event.previous_hash != previous:
                return False
            expected = _digest({
                "sequence": event.sequence, "action": event.action,
                "task_id": event.task_id, "details_digest": event.details_digest,
                "previous_hash": event.previous_hash,
            })
            if event.event_hash != expected:
                return False
            previous = event.event_hash
        return True

    def _active(self, campaign_id: str) -> Campaign:
        campaign = self.get_campaign(campaign_id)
        if campaign.state != CampaignState.ACTIVE:
            raise ValueError("campaign must be active")
        return campaign

    @staticmethod
    def _task(campaign: Campaign, task_id: str) -> TaskRecord:
        try:
            return campaign.tasks[task_id]
        except KeyError as exc:
            raise KeyError("unknown task") from exc

    @staticmethod
    def _assert_dependencies_complete(campaign: Campaign, task: TaskRecord) -> None:
        for dependency in task.spec.dependencies:
            if campaign.tasks[dependency].state != TaskState.COMPLETED:
                raise ValueError("all dependencies must be completed")

    @staticmethod
    def _refresh_ready(campaign: Campaign) -> None:
        if campaign.state != CampaignState.ACTIVE:
            return
        for task in campaign.tasks.values():
            if task.state != TaskState.PLANNED:
                continue
            if all(campaign.tasks[d].state == TaskState.COMPLETED
                   for d in task.spec.dependencies):
                task.state = TaskState.READY

    @staticmethod
    def _refresh_campaign_terminal(campaign: Campaign) -> None:
        if all(task.state == TaskState.COMPLETED for task in campaign.tasks.values()):
            campaign.state = CampaignState.COMPLETED
            ScientificCampaignOrchestrator._record(campaign, "CAMPAIGN_COMPLETED", None, {})

    @staticmethod
    def _record(campaign: Campaign, action: str, task_id: Optional[str],
                details: dict) -> None:
        previous = campaign.audit[-1].event_hash if campaign.audit else "0" * 64
        sequence = len(campaign.audit)
        details_digest = _digest(details)
        payload = {
            "sequence": sequence, "action": action, "task_id": task_id,
            "details_digest": details_digest, "previous_hash": previous,
        }
        campaign.audit.append(AuditEvent(
            sequence, action, task_id, details_digest, previous, _digest(payload)
        ))
