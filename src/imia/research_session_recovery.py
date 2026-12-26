"""Fail-closed recovery of mainline research sessions from durable event history.

A checkpoint is a resumable state snapshot bound to the verified event-chain head.
Restoration is inert: no adapters are invoked and interrupted RUNNING sessions become
PAUSED. Scheduler, learning-ledger, and approval-registry snapshots are validated before
the session is installed and are exposed together in a typed recovery bundle.
"""
from __future__ import annotations

import hashlib
import json
import math
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from imia.open_ended_research_orchestrator import ResearchSession
from imia.research_learning import ResearchLearningLedger
from imia.research_scheduler import AdaptiveResearchScheduler
from imia.approval_registry import ApprovalRegistry
from imia.millennium_artifact_store import verify_stored_artifact
from imia.research_event_store import (
    ResearchEventIntegrityError,
    ResearchEventStore,
    canonical_json,
    event_digest,
)

LEGACY_CHECKPOINT_SCHEMA = "imia.research-session-checkpoint.v1"
CHECKPOINT_SCHEMA = "imia.research-session-checkpoint.v2"
_ALLOWED_STATES = frozenset({
    "CREATED", "RUNNING", "PAUSED", "EXHAUSTED", "LIMIT_REACHED",
})


@dataclass(frozen=True)
class RecoveredResearchSession:
    """Coherent inert recovery bundle; execution remains host-authorized."""

    session_id: str
    session: ResearchSession
    scheduler: AdaptiveResearchScheduler | None
    learning_ledger: ResearchLearningLedger | None
    approval_registry: ApprovalRegistry | None
    event_store: ResearchEventStore | None = None
    policy_state: str = "RECOVERED_INERT"
    requires_explicit_authorization: bool = True
    adapters_dispatched: bool = False
    external_effects_replayed: bool = False

    def authorize_interrupted_task_resume(
        self,
        task_id: str,
        *,
        actual_cost: float,
        reason: str,
        available_budget: float,
        policy_authorizer: Any,
        approval_validator: Any,
    ) -> dict[str, Any]:
        """Resolve an interrupted task only after explicit host policy and approval checks.

        This method never dispatches an adapter or starts a worker. It resolves the
        uncertain prior attempt, then asks the scheduler to reserve resources again.
        The caller must separately invoke the worker boundary after reviewing the
        returned schedule.
        """
        if self.policy_state != "RECOVERED_INERT" or not self.requires_explicit_authorization:
            raise ValueError("session is not awaiting explicit recovery authorization")
        if self.scheduler is None:
            raise ValueError("recovery bundle has no scheduler state")
        # Validate every caller-controlled scheduler input before invoking host
        # callbacks or mutating the recovered task. In particular, schedule()
        # validates its budget, so defer that validation here would allow
        # recover_interrupted() to commit an in-memory transition first.
        if (
            isinstance(actual_cost, bool)
            or not isinstance(actual_cost, (int, float))
            or not math.isfinite(actual_cost)
            or actual_cost < 0
        ):
            raise ValueError("actual_cost must be finite and non-negative")
        if (
            isinstance(available_budget, bool)
            or not isinstance(available_budget, (int, float))
            or not math.isfinite(available_budget)
            or available_budget < 0
        ):
            raise ValueError("available_budget must be finite and non-negative")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason must be a non-empty string")
        if not callable(policy_authorizer) or not callable(approval_validator):
            raise TypeError("host policy and approval validators must be callable")
        task = self.scheduler.task_snapshot(task_id)
        if not task["recovery_required"]:
            raise ValueError("task is not awaiting interrupted-task recovery")
        authorization_context = {
            "session_id": self.session_id,
            "session_state": self.session.state,
            "task": task,
            "approval_registry_available": self.approval_registry is not None,
        }
        if policy_authorizer(authorization_context) is not True:
            raise PermissionError("host policy authorization denied interrupted-task resume")
        if approval_validator(authorization_context) is not True:
            raise PermissionError("host approval validation denied interrupted-task resume")

        recovered = self.scheduler.recover_interrupted(
            task_id,
            actual_cost=actual_cost,
            reason=reason,
            retryable=True,
        )
        schedule = self.scheduler.schedule(available_budget=available_budget)
        assigned = any(item.get("task_id") == task_id for item in schedule["assigned"])
        return {
            "authorized": True,
            "policy_authorized": True,
            "approval_validated": True,
            "task_recovery": recovered,
            "schedule": schedule,
            "task_reserved": assigned,
            "task_started": False,
            "adapter_dispatched": False,
            "external_effect_replayed": False,
        }

    def authorize_reserved_task_start(
        self,
        task_id: str,
        *,
        policy_authorizer: Any,
        approval_validator: Any,
    ) -> dict[str, Any]:
        """Gate the scheduler's SCHEDULED -> RUNNING transition at the host boundary.

        This records scheduler start state only. It does not dispatch an adapter,
        invoke a worker, or guarantee that an external effect has begun.
        """
        if self.policy_state != "RECOVERED_INERT" or not self.requires_explicit_authorization:
            raise ValueError("session is not awaiting explicit recovery authorization")
        if self.scheduler is None:
            raise ValueError("recovery bundle has no scheduler state")
        if not callable(policy_authorizer) or not callable(approval_validator):
            raise TypeError("host policy and approval validators must be callable")
        if self.event_store is None:
            raise ValueError("durable task start requires an event store")
        with self.scheduler._lock:
            task = self.scheduler.task_snapshot(task_id)
            if task["recovery_required"] or task["status"] != "SCHEDULED":
                raise ValueError("task must be explicitly recovered and reserved before start")
            context = {
                "session_id": self.session_id,
                "session_state": self.session.state,
                "task": task,
                "approval_registry_available": self.approval_registry is not None,
            }
            if policy_authorizer(context) is not True:
                raise PermissionError("host policy authorization denied task start")
            if approval_validator(context) is not True:
                raise PermissionError("host approval validation denied task start")
            started = _commit_authorized_task_start(
                self.event_store, self.session, self.scheduler, task_id,
            )
        return {
            "authorized": True,
            "policy_authorized": True,
            "approval_validated": True,
            "task": started,
            "task_started": True,
            "adapter_dispatched": False,
            "external_effect_started": False,
        }


def _commit_authorized_task_start(
    event_store: ResearchEventStore,
    session: ResearchSession,
    scheduler: AdaptiveResearchScheduler,
    task_id: str,
) -> dict[str, Any]:
    """Atomically persist a scheduler start, audit event, and checkpoint bindings.

    The scheduler lock is held by the caller. A detached candidate is mutated first;
    the live scheduler is replaced only after SQLite commits successfully.
    """
    current = scheduler.task_snapshot(task_id)
    if current["recovery_required"] or current["status"] != "SCHEDULED":
        raise ValueError(
            "task must remain explicitly recovered and reserved before start"
        )
    candidate = AdaptiveResearchScheduler.from_snapshot(
        scheduler.snapshot(), mark_interrupted=False,
    )
    started = candidate.start(task_id)
    events = session.events
    previous = events[-1]["event_digest"] if events else "0" * 64
    event = {
        "sequence": len(events),
        "event_type": "TASK_START_AUTHORIZED",
        "payload": {
            "task_id": task_id,
            "attempt": started["attempts"],
            "status": started["status"],
            "reservation": started["reservation"],
            "policy_authorized": True,
            "approval_validated": True,
            "adapter_dispatched": False,
            "external_effect_started": False,
        },
        "previous_digest": previous,
    }
    event["event_digest"] = event_digest(event)
    scheduler_snapshot = candidate.snapshot()
    scheduler_json = canonical_json(scheduler_snapshot)
    scheduler_digest = _digest(scheduler_snapshot)
    with sqlite3.connect(
        event_store.database, timeout=event_store.timeout,
    ) as connection:
        connection.execute("PRAGMA synchronous = FULL")
        connection.execute("BEGIN IMMEDIATE")
        head = connection.execute(
            "SELECT event_count, head_digest FROM session_heads WHERE session_id = ?",
            (session.session_id,),
        ).fetchone()
        expected = (len(events), previous)
        actual = (head[0], head[1]) if head else (0, "0" * 64)
        if actual != expected:
            raise ResearchEventIntegrityError(
                "event-store head changed before durable task start"
            )
        session_checkpoint = connection.execute(
            """SELECT event_count, head_digest FROM research_session_checkpoints
               WHERE session_id = ?""",
            (session.session_id,),
        ).fetchone()
        scheduler_checkpoint = connection.execute(
            """SELECT event_count, head_digest FROM research_scheduler_checkpoints
               WHERE session_id = ?""",
            (session.session_id,),
        ).fetchone()
        if session_checkpoint != expected or scheduler_checkpoint != expected:
            raise ResearchEventIntegrityError(
                "session and scheduler checkpoints must both match "
                "the current event head"
            )
        for table in ("research_learning_checkpoints", "research_approval_checkpoints"):
            component = connection.execute(
                f"SELECT event_count, head_digest FROM {table} WHERE session_id = ?",
                (session.session_id,),
            ).fetchone()
            if component is not None and component != expected:
                raise ResearchEventIntegrityError(
                    f"{table} is not bound to the current event head"
                )
        connection.execute(
            """INSERT INTO research_events
               (session_id, sequence, event_json, event_digest)
               VALUES (?, ?, ?, ?)""",
            (
                session.session_id, event["sequence"], canonical_json(event),
                event["event_digest"],
            ),
        )
        connection.execute(
            """UPDATE session_heads SET event_count = ?, head_digest = ?
               WHERE session_id = ?""",
            (len(events) + 1, event["event_digest"], session.session_id),
        )
        connection.execute(
            """UPDATE research_session_checkpoints
               SET event_count = ?, head_digest = ? WHERE session_id = ?""",
            (len(events) + 1, event["event_digest"], session.session_id),
        )
        connection.execute(
            """UPDATE research_scheduler_checkpoints
               SET event_count = ?, head_digest = ?, snapshot_json = ?,
                   snapshot_digest = ?
               WHERE session_id = ?""",
            (len(events) + 1, event["event_digest"], scheduler_json,
             scheduler_digest, session.session_id),
        )
        for table in ("research_learning_checkpoints", "research_approval_checkpoints"):
            connection.execute(
                f"UPDATE {table} SET event_count = ?, head_digest = ? "
                "WHERE session_id = ?",
                (len(events) + 1, event["event_digest"], session.session_id),
            )
    # Keep the live scheduler lock object: the caller currently holds it, and
    # replacing it would let another thread enter through a new unlocked RLock.
    live_lock = scheduler._lock
    scheduler_state = {
        key: value for key, value in candidate.__dict__.items() if key != "_lock"
    }
    scheduler.__dict__.update(scheduler_state)
    scheduler._lock = live_lock
    events.append(event)
    return scheduler.task_snapshot(task_id)


def _digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()




def _validate_learning_approval_bindings(
    snapshot: dict[str, Any],
    approval_registry: ApprovalRegistry | None,
) -> int:
    """Require every restored priority adjustment to bind to a consumed approval.

    The learning ledger's callback validates host policy, while this check binds
    each review record to the separately recovered, signed approval-registry state.
    A digest or review-history entry alone never recreates an approval.
    """
    history = snapshot.get("priority_review_history", {})
    records = [
        record
        for session_records in history.values()
        for record in session_records
    ]
    if not records:
        return 0
    if approval_registry is None:
        raise ResearchEventIntegrityError(
            "priority review history requires a recovered approval registry"
        )
    for review in records:
        approval_id = review.get("approval_record_id")
        try:
            approval = approval_registry.record_snapshot(approval_id)
        except (KeyError, TypeError, ValueError) as exc:
            raise ResearchEventIntegrityError(
                "priority review references an unknown approval record"
            ) from exc
        if (
            approval.get("status") != "CONSUMED"
            or approval.get("request_digest") != review.get("approval_request_digest")
            or approval.get("approver_id") != review.get("approver_id")
            or _digest(approval.get("reason")) != review.get("reason_digest")
        ):
            raise ResearchEventIntegrityError(
                "priority review does not match its consumed approval record"
            )
        consumed_at = approval.get("consumed_at")
        approved_at = review.get("approved_at")
        expires_at = approval.get("expires_at")
        if (
            isinstance(consumed_at, bool) or not isinstance(consumed_at, (int, float))
            or not math.isfinite(consumed_at)
            or isinstance(approved_at, bool) or not isinstance(approved_at, (int, float))
            or not math.isfinite(approved_at)
            or isinstance(expires_at, bool) or not isinstance(expires_at, (int, float))
            or not math.isfinite(expires_at)
            or consumed_at > approved_at or approved_at >= expires_at
        ):
            raise ResearchEventIntegrityError(
                "priority review approval consumption time is invalid"
            )
    return len(records)


def _validate_session_payload(
    payload: Any, session_id: str, *, allow_legacy: bool = False,
) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ResearchEventIntegrityError("checkpoint payload must be an object")
    required = {
        "session_id", "seed_questions", "state", "results", "queue",
        "processed_questions", "spent", "remaining", "question_limit",
    }
    has_orchestrator_config = "orchestrator_config" in payload
    has_artifacts = "artifacts" in payload
    if has_orchestrator_config:
        required.add("orchestrator_config")
    if has_artifacts:
        required.add("artifacts")
    if set(payload) != required or payload.get("session_id") != session_id:
        raise ResearchEventIntegrityError("checkpoint fields or session identity are invalid")
    if has_artifacts:
        _validate_artifact_manifests(payload["artifacts"])
    if not has_orchestrator_config and not allow_legacy:
        raise ResearchEventIntegrityError(
            "legacy checkpoint requires explicit migration before restore"
        )
    if not isinstance(payload["state"], str) or payload["state"] not in _ALLOWED_STATES:
        raise ResearchEventIntegrityError("checkpoint session state is invalid")
    for field in ("seed_questions", "results", "queue", "processed_questions"):
        if not isinstance(payload[field], list):
            raise ResearchEventIntegrityError(f"checkpoint {field} must be a list")
    if not payload["seed_questions"] or any(
        not isinstance(item, str) or not item.strip() for item in payload["seed_questions"]
    ):
        raise ResearchEventIntegrityError("checkpoint seed questions are invalid")
    if any(not isinstance(item, dict) or not isinstance(item.get("question"), str)
           or not item["question"].strip() for item in payload["queue"]):
        raise ResearchEventIntegrityError("checkpoint queue contains an invalid item")
    if any(not isinstance(item, str) or not item.strip()
           for item in payload["processed_questions"]):
        raise ResearchEventIntegrityError("checkpoint processed questions are invalid")
    for field in ("spent", "remaining"):
        value = payload[field]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ResearchEventIntegrityError(f"checkpoint {field} must be finite and non-negative")
    limit = payload["question_limit"]
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ResearchEventIntegrityError("checkpoint question_limit is invalid")
    if "orchestrator_config" in payload:
        config = payload["orchestrator_config"]
        if not isinstance(config, dict) or set(config) != {
            "total_budget", "max_questions", "policy",
        }:
            raise ResearchEventIntegrityError("checkpoint orchestrator configuration is invalid")
        total_budget = config["total_budget"]
        max_questions = config["max_questions"]
        policy = config["policy"]
        if (isinstance(total_budget, bool) or not isinstance(total_budget, (int, float))
                or not math.isfinite(total_budget) or total_budget < 0):
            raise ResearchEventIntegrityError("checkpoint total_budget is invalid")
        if isinstance(max_questions, bool) or not isinstance(max_questions, int) or max_questions < 1:
            raise ResearchEventIntegrityError("checkpoint max_questions is invalid")
        if max_questions != limit:
            raise ResearchEventIntegrityError("checkpoint question limits disagree")
        spent = payload["spent"]
        remaining = payload["remaining"]
        if (spent > total_budget or remaining > total_budget
                or not math.isclose(
                    spent + remaining, total_budget,
                    rel_tol=1e-12, abs_tol=1e-9,
                )):
            raise ResearchEventIntegrityError(
                "checkpoint budget counters do not reconcile with total_budget"
            )
        if not isinstance(policy, dict) or set(policy) != {
            "max_estimated_cost", "require_approval_for_external_effects",
            "require_approval_for_sensitive_actions",
            "require_approval_for_irreversible_actions",
            "require_approval_for_physical_world_actions", "schema",
        }:
            raise ResearchEventIntegrityError("checkpoint research policy configuration is invalid")
        if (policy.get("schema") != "imia.open-research-policy.v1"
                or isinstance(policy.get("max_estimated_cost"), bool)
                or not isinstance(policy.get("max_estimated_cost"), (int, float))
                or not math.isfinite(policy["max_estimated_cost"])
                or policy["max_estimated_cost"] < 0
                or any(type(policy.get(name)) is not bool for name in (
                    "require_approval_for_external_effects",
                    "require_approval_for_sensitive_actions",
                    "require_approval_for_irreversible_actions",
                    "require_approval_for_physical_world_actions",
                ))):
            raise ResearchEventIntegrityError("checkpoint research policy values are invalid")
    return payload


_ARTIFACT_MANIFEST_FIELDS = {
    "artifact_id", "kind", "source_url", "source_revision", "media_type",
    "original_filename", "byte_count", "sha256", "storage_uri",
    "ingestion_state", "verification_scope", "mathematical_review_state",
}


def _validate_artifact_manifests(manifests: Any) -> list[dict[str, Any]]:
    if not isinstance(manifests, list):
        raise ResearchEventIntegrityError("checkpoint artifacts must be a list")
    seen_ids: set[str] = set()
    stable: list[dict[str, Any]] = []
    for manifest in manifests:
        if not isinstance(manifest, dict) or set(manifest) != _ARTIFACT_MANIFEST_FIELDS:
            raise ResearchEventIntegrityError("artifact manifest fields are invalid")
        if any(not isinstance(manifest.get(name), str) or not manifest[name].strip()
               for name in ("artifact_id", "kind", "source_url", "source_revision",
                            "media_type", "original_filename", "storage_uri",
                            "ingestion_state", "verification_scope",
                            "mathematical_review_state")):
            raise ResearchEventIntegrityError("artifact manifest metadata is invalid")
        digest = manifest["sha256"]
        if (not isinstance(digest, str) or len(digest) != 64
                or any(char not in "0123456789abcdef" for char in digest)):
            raise ResearchEventIntegrityError("artifact manifest SHA-256 is invalid")
        if manifest["storage_uri"] != f"sha256:{digest}":
            raise ResearchEventIntegrityError("artifact storage URI does not match digest")
        size = manifest["byte_count"]
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ResearchEventIntegrityError("artifact byte_count is invalid")
        if manifest["artifact_id"] in seen_ids:
            raise ResearchEventIntegrityError("duplicate artifact identity")
        seen_ids.add(manifest["artifact_id"])
        stable.append(json.loads(canonical_json(manifest)))
    return stable


def _verify_artifact_manifests(
    manifests: list[dict[str, Any]], store_dir: str | Path | None,
) -> list[dict[str, Any]]:
    stable = _validate_artifact_manifests(manifests)
    if stable and store_dir is None:
        raise ResearchEventIntegrityError(
            "artifact store directory is required to reconcile checkpoint artifacts"
        )
    for manifest in stable:
        try:
            result = verify_stored_artifact(manifest, store_dir=store_dir)
        except (OSError, TypeError, ValueError) as exc:
            raise ResearchEventIntegrityError(
                f"checkpoint artifact {manifest['artifact_id']} failed reconciliation: {exc}"
            ) from exc
        if result.get("valid") is not True:
            raise ResearchEventIntegrityError(
                f"checkpoint artifact {manifest['artifact_id']} digest or size mismatch"
            )
    return stable


class ResearchSessionRecovery:
    """Persist and restore orchestrator session state against a verified event chain."""

    def __init__(self, event_store: ResearchEventStore) -> None:
        if not isinstance(event_store, ResearchEventStore):
            raise TypeError("event_store must be a ResearchEventStore")
        self.event_store = event_store
        with sqlite3.connect(event_store.database) as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS research_session_checkpoints (
                    session_id TEXT PRIMARY KEY,
                    schema TEXT NOT NULL,
                    event_count INTEGER NOT NULL,
                    head_digest TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_digest TEXT NOT NULL
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS research_scheduler_checkpoints (
                    session_id TEXT PRIMARY KEY,
                    schema TEXT NOT NULL,
                    event_count INTEGER NOT NULL,
                    head_digest TEXT NOT NULL,
                    snapshot_json TEXT NOT NULL,
                    snapshot_digest TEXT NOT NULL
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS research_approval_checkpoints (
                    session_id TEXT PRIMARY KEY,
                    schema TEXT NOT NULL,
                    event_count INTEGER NOT NULL,
                    head_digest TEXT NOT NULL,
                    snapshot_json TEXT NOT NULL,
                    snapshot_digest TEXT NOT NULL
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS research_learning_checkpoints (
                    session_id TEXT PRIMARY KEY,
                    schema TEXT NOT NULL,
                    event_count INTEGER NOT NULL,
                    head_digest TEXT NOT NULL,
                    snapshot_json TEXT NOT NULL,
                    snapshot_digest TEXT NOT NULL
                )"""
            )

    def migrate_legacy_checkpoint(
        self, orchestrator: Any, session_id: str, *, actor: str, reason: str,
    ) -> dict[str, Any]:
        """Explicitly bind a v1 checkpoint to host-supplied runtime policy and upgrade it."""
        if getattr(orchestrator, "event_store", None) is not self.event_store:
            raise ValueError("orchestrator must use this recovery store's event store")
        if not isinstance(actor, str) or not actor.strip():
            raise ValueError("migration actor must be a non-empty string")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("migration reason must be a non-empty string")
        runtime_config = {
            "total_budget": orchestrator.total_budget,
            "max_questions": orchestrator.max_questions,
            "policy": orchestrator.policy.to_dict(),
        }
        events = self.event_store.read_events(session_id)
        with sqlite3.connect(
            self.event_store.database, timeout=self.event_store.timeout,
        ) as connection:
            connection.execute("PRAGMA synchronous = FULL")
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                """SELECT schema, event_count, head_digest, payload_json, payload_digest
                   FROM research_session_checkpoints WHERE session_id = ?""",
                (session_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"no checkpoint for session: {session_id}")
            schema, count, head, payload_json, payload_digest = row
            durable_head = connection.execute(
                "SELECT event_count, head_digest FROM session_heads WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            expected_head = (count, head)
            if durable_head != expected_head:
                raise ResearchEventIntegrityError(
                    "event-store head changed before checkpoint schema migration"
                )
            actual_event_head = events[-1]["event_digest"] if events else "0" * 64
            if count != len(events) or head != actual_event_head:
                raise ResearchEventIntegrityError(
                    "checkpoint is stale relative to the verified event chain"
                )
            if schema == CHECKPOINT_SCHEMA:
                try:
                    current_payload = json.loads(payload_json)
                except (TypeError, ValueError) as exc:
                    raise ResearchEventIntegrityError("checkpoint JSON is invalid") from exc
                _validate_session_payload(current_payload, session_id)
                if _digest(current_payload) != payload_digest:
                    raise ResearchEventIntegrityError("checkpoint payload digest is invalid")
                if canonical_json(current_payload["orchestrator_config"]) != canonical_json(runtime_config):
                    raise ResearchEventIntegrityError(
                        "runtime orchestrator budget, limits, or policy differ from checkpoint"
                    )
                return {
                    "session_id": session_id, "schema": CHECKPOINT_SCHEMA,
                    "already_migrated": True, "migrated": False,
                    "event_count": count, "head_digest": head,
                }
            if schema != LEGACY_CHECKPOINT_SCHEMA:
                raise ResearchEventIntegrityError("unsupported checkpoint schema for migration")
            actual_head = events[-1]["event_digest"] if events else "0" * 64
            if count != len(events) or head != actual_head:
                raise ResearchEventIntegrityError(
                    "legacy checkpoint is stale relative to the event chain"
                )
            try:
                payload = json.loads(payload_json)
            except (TypeError, ValueError) as exc:
                raise ResearchEventIntegrityError("legacy checkpoint JSON is invalid") from exc
            if _digest(payload) != payload_digest:
                raise ResearchEventIntegrityError("legacy checkpoint payload digest is invalid")
            _validate_session_payload(payload, session_id, allow_legacy=True)
            if "orchestrator_config" in payload and (
                canonical_json(payload["orchestrator_config"]) != canonical_json(runtime_config)
            ):
                raise ResearchEventIntegrityError(
                    "runtime orchestrator budget, limits, or policy differ from legacy checkpoint"
                )
            payload["orchestrator_config"] = runtime_config
            payload.setdefault("artifacts", [])
            _validate_session_payload(payload, session_id)
            component_tables = (
                "research_scheduler_checkpoints",
                "research_learning_checkpoints",
                "research_approval_checkpoints",
            )
            for table in component_tables:
                component = connection.execute(
                    f"SELECT event_count, head_digest FROM {table} WHERE session_id = ?",
                    (session_id,),
                ).fetchone()
                if component is not None and component != (count, head):
                    raise ResearchEventIntegrityError(
                        f"{table} checkpoint is not bound to the legacy checkpoint head"
                    )
            new_digest = _digest(payload)
            migration_event = {
                "sequence": len(events),
                "event_type": "CHECKPOINT_SCHEMA_MIGRATED",
                "payload": {
                    "from_schema": LEGACY_CHECKPOINT_SCHEMA,
                    "to_schema": CHECKPOINT_SCHEMA,
                    "legacy_payload_digest": payload_digest,
                    "new_payload_digest": new_digest,
                    "orchestrator_config_digest": _digest(runtime_config),
                    "actor": actor.strip(),
                    "reason": reason.strip(),
                    "adapters_dispatched": False,
                    "external_effects_replayed": False,
                },
                "previous_digest": head,
            }
            migration_event["event_digest"] = event_digest(migration_event)
            new_json = canonical_json(payload)
            new_count = count + 1
            new_head = migration_event["event_digest"]
            connection.execute(
                """INSERT INTO research_events
                   (session_id, sequence, event_json, event_digest)
                   VALUES (?, ?, ?, ?)""",
                (session_id, migration_event["sequence"],
                 canonical_json(migration_event), new_head),
            )
            connection.execute(
                """UPDATE session_heads SET event_count = ?, head_digest = ?
                   WHERE session_id = ?""",
                (new_count, new_head, session_id),
            )
            connection.execute(
                """UPDATE research_session_checkpoints
                   SET schema = ?, event_count = ?, head_digest = ?,
                       payload_json = ?, payload_digest = ?
                   WHERE session_id = ?""",
                (CHECKPOINT_SCHEMA, new_count, new_head, new_json, new_digest, session_id),
            )
            for table in component_tables:
                connection.execute(
                    f"UPDATE {table} SET event_count = ?, head_digest = ? WHERE session_id = ?",
                    (new_count, new_head, session_id),
                )
        return {
            "session_id": session_id, "schema": CHECKPOINT_SCHEMA,
            "migrated": True, "already_migrated": False,
            "event_count": new_count, "head_digest": new_head,
            "checkpoint_digest": new_digest,
        }

    def checkpoint(
        self, orchestrator: Any, session_id: str,
        *, learning_ledger: ResearchLearningLedger | None = None,
        scheduler: AdaptiveResearchScheduler | None = None,
        approval_registry: ApprovalRegistry | None = None,
        artifact_manifests: list[dict[str, Any]] | None = None,
        artifact_store_dir: str | Path | None = None,
    ) -> dict[str, Any]:
        if getattr(orchestrator, "event_store", None) is not self.event_store:
            raise ValueError("orchestrator must use this recovery store's event store")
        if learning_ledger is not None and not isinstance(learning_ledger, ResearchLearningLedger):
            raise TypeError("learning_ledger must be a ResearchLearningLedger or None")
        if scheduler is not None and not isinstance(scheduler, AdaptiveResearchScheduler):
            raise TypeError("scheduler must be an AdaptiveResearchScheduler or None")
        if scheduler is not None and not scheduler.audit_is_valid():
            raise ResearchEventIntegrityError("scheduler event history is invalid")
        if approval_registry is not None and not isinstance(approval_registry, ApprovalRegistry):
            raise TypeError("approval_registry must be an ApprovalRegistry or None")
        if approval_registry is not None and not approval_registry.audit_is_valid():
            raise ResearchEventIntegrityError("approval registry event history is invalid")
        session = orchestrator._get(session_id)
        events = self.event_store.read_events(session_id)
        if events != session.events or not orchestrator.audit_is_valid(session_id):
            raise ResearchEventIntegrityError("in-memory session does not match verified event history")
        verified_artifacts = _verify_artifact_manifests(
            [] if artifact_manifests is None else artifact_manifests, artifact_store_dir,
        )
        payload = {
            "session_id": session.session_id,
            "artifacts": verified_artifacts,
            "seed_questions": list(session.seed_questions),
            "state": session.state,
            "results": session.results,
            "queue": session.queue,
            "processed_questions": session.processed_questions,
            "spent": session.spent,
            "remaining": session.remaining,
            "question_limit": session.question_limit,
            "orchestrator_config": {
                "total_budget": orchestrator.total_budget,
                "max_questions": orchestrator.max_questions,
                "policy": orchestrator.policy.to_dict(),
            },
        }
        stable_payload = json.loads(canonical_json(payload))
        event_count = len(events)
        head_digest = events[-1]["event_digest"] if events else "0" * 64
        payload_json = canonical_json(stable_payload)
        payload_digest = _digest(stable_payload)
        learning_snapshot = learning_ledger.snapshot() if learning_ledger is not None else None
        learning_json = canonical_json(learning_snapshot) if learning_snapshot is not None else None
        learning_digest = _digest(learning_snapshot) if learning_snapshot is not None else None
        scheduler_snapshot = scheduler.snapshot() if scheduler is not None else None
        scheduler_json = canonical_json(scheduler_snapshot) if scheduler_snapshot is not None else None
        scheduler_digest = _digest(scheduler_snapshot) if scheduler_snapshot is not None else None
        approval_snapshot = approval_registry.recovery_snapshot() if approval_registry is not None else None
        approval_json = canonical_json(approval_snapshot) if approval_snapshot is not None else None
        approval_digest = _digest(approval_snapshot) if approval_snapshot is not None else None
        with sqlite3.connect(
            self.event_store.database, timeout=self.event_store.timeout,
        ) as connection:
            connection.execute("BEGIN IMMEDIATE")
            # Snapshot serialization happens before the write transaction. Recheck
            # the event-store head while holding the write lock so a concurrent
            # append cannot make this checkpoint appear current when it is stale.
            head = connection.execute(
                "SELECT event_count, head_digest FROM session_heads WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            actual_head = (head[0], head[1]) if head is not None else (0, "0" * 64)
            if actual_head != (event_count, head_digest):
                raise ResearchEventIntegrityError(
                    "event-store head changed during checkpoint"
                )
            connection.execute(
                """INSERT INTO research_session_checkpoints
                   (session_id, schema, event_count, head_digest, payload_json, payload_digest)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(session_id) DO UPDATE SET
                   schema=excluded.schema, event_count=excluded.event_count,
                   head_digest=excluded.head_digest, payload_json=excluded.payload_json,
                   payload_digest=excluded.payload_digest""",
                (session_id, CHECKPOINT_SCHEMA, event_count, head_digest,
                 payload_json, payload_digest),
            )
            if scheduler_snapshot is None:
                connection.execute(
                    "DELETE FROM research_scheduler_checkpoints WHERE session_id = ?",
                    (session_id,),
                )
            else:
                connection.execute(
                    """INSERT INTO research_scheduler_checkpoints
                       (session_id, schema, event_count, head_digest, snapshot_json, snapshot_digest)
                       VALUES (?, ?, ?, ?, ?, ?)
                       ON CONFLICT(session_id) DO UPDATE SET
                       schema=excluded.schema, event_count=excluded.event_count,
                       head_digest=excluded.head_digest, snapshot_json=excluded.snapshot_json,
                       snapshot_digest=excluded.snapshot_digest""",
                    (session_id, "imia.scheduler-checkpoint.v1", event_count,
                     head_digest, scheduler_json, scheduler_digest),
                )
            if approval_snapshot is None:
                connection.execute(
                    "DELETE FROM research_approval_checkpoints WHERE session_id = ?",
                    (session_id,),
                )
            else:
                connection.execute(
                    """INSERT INTO research_approval_checkpoints
                       (session_id, schema, event_count, head_digest, snapshot_json, snapshot_digest)
                       VALUES (?, ?, ?, ?, ?, ?)
                       ON CONFLICT(session_id) DO UPDATE SET
                       schema=excluded.schema, event_count=excluded.event_count,
                       head_digest=excluded.head_digest, snapshot_json=excluded.snapshot_json,
                       snapshot_digest=excluded.snapshot_digest""",
                    (session_id, "imia.approval-checkpoint.v1", event_count,
                     head_digest, approval_json, approval_digest),
                )
            if learning_snapshot is None:
                connection.execute(
                    "DELETE FROM research_learning_checkpoints WHERE session_id = ?",
                    (session_id,),
                )
            else:
                connection.execute(
                    """INSERT INTO research_learning_checkpoints
                       (session_id, schema, event_count, head_digest, snapshot_json, snapshot_digest)
                       VALUES (?, ?, ?, ?, ?, ?)
                       ON CONFLICT(session_id) DO UPDATE SET
                       schema=excluded.schema, event_count=excluded.event_count,
                       head_digest=excluded.head_digest, snapshot_json=excluded.snapshot_json,
                       snapshot_digest=excluded.snapshot_digest""",
                    (session_id, "imia.research-learning-checkpoint.v1", event_count,
                     head_digest, learning_json, learning_digest),
                )
        return {
            "session_id": session_id, "schema": CHECKPOINT_SCHEMA,
            "event_count": event_count, "head_digest": head_digest,
            "checkpoint_digest": payload_digest,
            "learning_ledger_checkpointed": learning_snapshot is not None,
            "scheduler_checkpointed": scheduler_snapshot is not None,
            "approval_registry_checkpointed": approval_snapshot is not None,
            "restored": False,
        }


    def _append_recovery_event_and_advance_checkpoints(
        self,
        session: ResearchSession,
        *,
        checkpoint_digest: str,
        interrupted_state: str,
    ) -> None:
        """Atomically append inert-recovery evidence and advance checkpoint heads."""
        events = session.events
        previous = events[-1]["event_digest"] if events else "0" * 64
        event = {
            "sequence": len(events),
            "event_type": "SESSION_RECOVERED_INERT",
            "payload": {
                "checkpoint_digest": checkpoint_digest,
                "interrupted_state": interrupted_state,
                "restored_state": session.state,
                "adapters_dispatched": False,
                "external_effects_replayed": False,
            },
            "previous_digest": previous,
        }
        event["event_digest"] = event_digest(event)
        with sqlite3.connect(self.event_store.database, timeout=self.event_store.timeout) as connection:
            connection.execute("PRAGMA synchronous = FULL")
            connection.execute("BEGIN IMMEDIATE")
            head = connection.execute(
                "SELECT event_count, head_digest FROM session_heads WHERE session_id = ?",
                (session.session_id,),
            ).fetchone()
            expected = (len(events), previous)
            if head is None:
                actual = (0, "0" * 64)
            else:
                actual = (head[0], head[1])
            if actual != expected:
                raise ResearchEventIntegrityError(
                    "event-store head changed during session recovery"
                )
            connection.execute(
                """INSERT INTO session_heads(session_id, event_count, head_digest)
                   VALUES (?, ?, ?)
                   ON CONFLICT(session_id) DO UPDATE SET
                   event_count=excluded.event_count, head_digest=excluded.head_digest""",
                (session.session_id, len(events) + 1, event["event_digest"]),
            )
            connection.execute(
                """INSERT INTO research_events
                   (session_id, sequence, event_json, event_digest)
                   VALUES (?, ?, ?, ?)""",
                (session.session_id, event["sequence"], canonical_json(event),
                 event["event_digest"]),
            )
            for table in (
                "research_session_checkpoints",
                "research_scheduler_checkpoints",
                "research_learning_checkpoints",
                "research_approval_checkpoints",
            ):
                connection.execute(
                    f"UPDATE {table} SET event_count = ?, head_digest = ? WHERE session_id = ?",
                    (len(events) + 1, event["event_digest"], session.session_id),
                )
        events.append(event)

    def restore(
        self, orchestrator: Any, session_id: str, *,
        evidence_verifier: Any = None, approval_validator: Any = None,
        approval_signing_key: bytes | None = None,
        authorize_approver: Any = None, approval_clock: Any = None,
        artifact_store_dir: str | Path | None = None,
    ) -> dict[str, Any]:
        if getattr(orchestrator, "event_store", None) is not self.event_store:
            raise ValueError("orchestrator must use this recovery store's event store")
        if session_id in orchestrator.sessions:
            raise ValueError("session already exists in this orchestrator")
        events = self.event_store.read_events(session_id)
        with sqlite3.connect(
            self.event_store.database, timeout=self.event_store.timeout,
        ) as connection:
            # Keep all checkpoint components in one SQLite read snapshot. Without
            # this explicit transaction, a concurrent checkpoint could commit
            # between SELECTs and produce a mixed-generation recovery bundle.
            connection.execute("BEGIN")
            row = connection.execute(
                """SELECT schema, event_count, head_digest, payload_json, payload_digest
                   FROM research_session_checkpoints WHERE session_id = ?""",
                (session_id,),
            ).fetchone()
            scheduler_row = connection.execute(
                """SELECT schema, event_count, head_digest, snapshot_json, snapshot_digest
                   FROM research_scheduler_checkpoints WHERE session_id = ?""",
                (session_id,),
            ).fetchone()
            approval_row = connection.execute(
                """SELECT schema, event_count, head_digest, snapshot_json, snapshot_digest
                   FROM research_approval_checkpoints WHERE session_id = ?""",
                (session_id,),
            ).fetchone()
            learning_row = connection.execute(
                """SELECT schema, event_count, head_digest, snapshot_json, snapshot_digest
                   FROM research_learning_checkpoints WHERE session_id = ?""",
                (session_id,),
            ).fetchone()
        if row is None:
            raise KeyError(f"no checkpoint for session: {session_id}")
        schema, event_count, head_digest, payload_json, payload_digest = row
        if schema != CHECKPOINT_SCHEMA:
            raise ResearchEventIntegrityError("unsupported checkpoint schema")
        actual_head = events[-1]["event_digest"] if events else "0" * 64
        if event_count != len(events) or head_digest != actual_head:
            raise ResearchEventIntegrityError("checkpoint is stale relative to the event chain")
        try:
            payload = json.loads(payload_json)
        except (TypeError, ValueError) as exc:
            raise ResearchEventIntegrityError("checkpoint JSON is invalid") from exc
        _validate_session_payload(payload, session_id)
        current_config = {
            "total_budget": orchestrator.total_budget,
            "max_questions": orchestrator.max_questions,
            "policy": orchestrator.policy.to_dict(),
        }
        if canonical_json(payload["orchestrator_config"]) != canonical_json(current_config):
            raise ResearchEventIntegrityError(
                "runtime orchestrator budget, limits, or policy differ from checkpoint"
            )
        if _digest(payload) != payload_digest:
            raise ResearchEventIntegrityError("checkpoint payload digest is invalid")
        artifact_manifests = _verify_artifact_manifests(
            payload.get("artifacts", []), artifact_store_dir,
        )
        restored_scheduler = None
        if scheduler_row is not None:
            (scheduler_schema, scheduler_event_count, scheduler_head,
             scheduler_json, scheduler_digest) = scheduler_row
            if scheduler_schema != "imia.scheduler-checkpoint.v1":
                raise ResearchEventIntegrityError("unsupported scheduler checkpoint schema")
            if scheduler_event_count != event_count or scheduler_head != head_digest:
                raise ResearchEventIntegrityError(
                    "scheduler checkpoint is not bound to session checkpoint"
                )
            try:
                scheduler_snapshot = json.loads(scheduler_json)
            except (TypeError, ValueError) as exc:
                raise ResearchEventIntegrityError("scheduler checkpoint JSON is invalid") from exc
            if _digest(scheduler_snapshot) != scheduler_digest:
                raise ResearchEventIntegrityError("scheduler checkpoint digest is invalid")
            try:
                restored_scheduler = AdaptiveResearchScheduler.from_snapshot(
                    scheduler_snapshot, mark_interrupted=True,
                )
            except (TypeError, ValueError, KeyError) as exc:
                raise ResearchEventIntegrityError(
                    f"scheduler checkpoint failed validation: {exc}"
                ) from exc
        approval_registry = None
        if approval_row is not None:
            (approval_schema, approval_event_count, approval_head,
             approval_json, approval_digest) = approval_row
            if approval_schema != "imia.approval-checkpoint.v1":
                raise ResearchEventIntegrityError("unsupported approval-registry checkpoint schema")
            if approval_event_count != event_count or approval_head != head_digest:
                raise ResearchEventIntegrityError(
                    "approval-registry checkpoint is not bound to session checkpoint"
                )
            if approval_signing_key is None or not callable(authorize_approver):
                raise ResearchEventIntegrityError(
                    "approval-registry restore requires host signing key and approver authorizer"
                )
            try:
                approval_snapshot = json.loads(approval_json)
            except (TypeError, ValueError) as exc:
                raise ResearchEventIntegrityError("approval-registry checkpoint JSON is invalid") from exc
            if _digest(approval_snapshot) != approval_digest:
                raise ResearchEventIntegrityError("approval-registry checkpoint digest is invalid")
            try:
                restore_args = {
                    "signing_key": approval_signing_key,
                    "authorize_approver": authorize_approver,
                }
                if approval_clock is not None:
                    restore_args["clock"] = approval_clock
                approval_registry = ApprovalRegistry.from_recovery_snapshot(
                    approval_snapshot, **restore_args,
                )
            except (TypeError, ValueError, KeyError) as exc:
                raise ResearchEventIntegrityError(
                    f"approval-registry checkpoint failed validation: {exc}"
                ) from exc
        learning_ledger = None
        if learning_row is not None:
            (learning_schema, learning_event_count, learning_head,
             learning_json, learning_digest) = learning_row
            if learning_schema != "imia.research-learning-checkpoint.v1":
                raise ResearchEventIntegrityError("unsupported learning-ledger checkpoint schema")
            if learning_event_count != event_count or learning_head != head_digest:
                raise ResearchEventIntegrityError(
                    "learning-ledger checkpoint is not bound to session checkpoint"
                )
            try:
                learning_snapshot = json.loads(learning_json)
            except (TypeError, ValueError) as exc:
                raise ResearchEventIntegrityError(
                    "learning-ledger checkpoint JSON is invalid"
                ) from exc
            if _digest(learning_snapshot) != learning_digest:
                raise ResearchEventIntegrityError("learning-ledger checkpoint digest is invalid")
            try:
                learning_ledger = ResearchLearningLedger.from_snapshot(
                    learning_snapshot,
                    evidence_verifier=evidence_verifier,
                    approval_validator=approval_validator,
                )
                _validate_learning_approval_bindings(
                    learning_snapshot, approval_registry,
                )
            except (TypeError, ValueError, KeyError, ResearchEventIntegrityError) as exc:
                raise ResearchEventIntegrityError(
                    f"learning-ledger checkpoint failed validation: {exc}"
                ) from exc
        session = ResearchSession(
            session_id=session_id,
            seed_questions=payload["seed_questions"],
            state="PAUSED" if payload["state"] == "RUNNING" else payload["state"],
            results=payload["results"],
            queue=payload["queue"],
            processed_questions=payload["processed_questions"],
            events=events,
            spent=float(payload["spent"]),
            remaining=float(payload["remaining"]),
            question_limit=payload["question_limit"],
        )
        # Append the recovery event and advance every component checkpoint's
        # event-chain binding in one SQLite transaction. Otherwise the first
        # successful restore would make the unchanged checkpoint stale, preventing
        # a second process restart from recovering the same session.
        self._append_recovery_event_and_advance_checkpoints(
            session,
            checkpoint_digest=payload_digest,
            interrupted_state=payload["state"],
        )
        recovery_bundle = RecoveredResearchSession(
            session_id=session_id,
            session=session,
            scheduler=restored_scheduler,
            learning_ledger=learning_ledger,
            approval_registry=approval_registry,
            event_store=self.event_store,
        )
        # Publish only after every component has validated and the durable
        # SESSION_RECOVERED_INERT event has committed successfully.
        orchestrator.sessions[session_id] = session
        return {
            **orchestrator.snapshot(session_id),
            "recovery_bundle": recovery_bundle,
            "restored": True,
            "recovery_checkpoint_digest": payload_digest,
            "artifacts_reconciled": len(artifact_manifests),
            "artifact_manifests": artifact_manifests,
            "adapters_dispatched": False,
            "external_effects_replayed": False,
            "learning_ledger_restored": learning_ledger is not None,
            "learning_ledger": learning_ledger,
            "approval_registry_restored": approval_registry is not None,
            "approval_registry": approval_registry,
            "scheduler_restored": restored_scheduler is not None,
            "scheduler": restored_scheduler,
        }
