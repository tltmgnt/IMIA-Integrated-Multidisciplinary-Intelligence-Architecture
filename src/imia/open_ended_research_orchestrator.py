"""Policy-governed open-ended research orchestration.

Adapters are injected and must return JSON-compatible actual outputs. Missing adapters
are reported, not simulated. Exploration remains independent of evidence promotion.
"""
from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping
from copy import deepcopy
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Any

from imia.approval_registry import ApprovalRegistry, approval_request_digest
from imia.open_research_policy import (
    EXPLORATORY_ACTIONS,
    OpenResearchPolicy,
    ResearchRequest,
    evaluate_research_request,
)
from imia.research_assurance_dashboard import build_research_assurance_dashboard
from imia.research_learning import ResearchLearningLedger, canonical_digest
from imia.research_planner import ResearchCandidate, plan_research_actions
from imia.research_scheduler import AdaptiveResearchScheduler, ResearchTaskSpec
from imia.research_state_store import ResearchStateStore
from imia.tool_adapters import ToolAdapterSpec, execute_tool_adapter

SCHEMA = "imia.open-ended-research-orchestrator.v1"
Adapter = Callable[[dict[str, Any]], Any] | ToolAdapterSpec


def _json_copy(value: Any) -> Any:
    """Return an immutable-by-reference JSON snapshot; reject unstable objects."""
    return json.loads(json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ))


def _canonical_digest(value: Any) -> str:
    raw = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return sha256(raw).hexdigest()


def _artifact_digest(artifact_id: str, artifact_type: str, payload: Any) -> str:
    """Match ResearchStateStore's immutable artifact-envelope digest."""
    return _canonical_digest({
        "artifact_id": artifact_id,
        "artifact_type": artifact_type,
        "payload": payload,
    })


@dataclass(frozen=True)
class ResearchAction:
    action_id: str
    action: str
    payload: dict[str, Any]
    estimated_cost: float = 0.0
    evidence_state: str = "UNVERIFIED"
    requires_external_effect: bool = False
    sensitive: bool = False
    irreversible: bool = False
    physical_world: bool = False
    approval_granted: bool = False


@dataclass
class ResearchSession:
    session_id: str
    seed_questions: list[str]
    state: str = "CREATED"
    results: list[dict[str, Any]] = field(default_factory=list)
    queue: list[dict[str, Any]] = field(default_factory=list)
    processed_questions: list[str] = field(default_factory=list)
    events: list[dict[str, Any]] = field(default_factory=list)
    spent: float = 0.0
    remaining: float = 0.0
    question_limit: int = 25
    scheduler: AdaptiveResearchScheduler | None = None
    recovery_required: bool = False
    recovery_details: dict[str, Any] = field(default_factory=dict)


class OpenEndedResearchOrchestrator:
    """Adaptive question/hypothesis/experiment loop behind W3.9 policy gates."""

    def __init__(
        self,
        adapters: Mapping[str, Adapter],
        policy: OpenResearchPolicy | None = None,
        total_budget: float = 100.0,
        max_questions: int = 25,
        max_parallel_tasks: int = 2,
        resource_cpu_units: int = 2,
        resource_memory_mb: int = 2048,
        approval_registry: ApprovalRegistry | None = None,
        state_store: ResearchStateStore | None = None,
        evidence_verifier: Callable[[dict[str, Any]], bool] | None = None,
    ) -> None:
        if not isinstance(adapters, Mapping):
            raise TypeError("adapters must be a mapping")
        for action, adapter in adapters.items():
            if action not in EXPLORATORY_ACTIONS:
                raise ValueError("adapters must use registered exploratory actions")
            if isinstance(adapter, ToolAdapterSpec):
                if adapter.action != action or adapter.validate():
                    raise ValueError("typed tool adapter must match its action and validate")
            elif not callable(adapter):
                raise TypeError("adapters must be callables or validated ToolAdapterSpec values")
        if (isinstance(total_budget, bool) or not isinstance(total_budget, (int, float))
                or not math.isfinite(total_budget) or total_budget < 0):
            raise ValueError("total_budget must be a finite non-negative number")
        if (
            isinstance(max_questions, bool)
            or not isinstance(max_questions, int)
            or max_questions < 1
        ):
            raise ValueError("max_questions must be a positive integer")
        self.adapters = dict(adapters)
        self.policy = policy or OpenResearchPolicy(max_estimated_cost=total_budget)
        if self.policy.validate():
            raise ValueError("policy is invalid")
        if approval_registry is not None and not isinstance(approval_registry, ApprovalRegistry):
            raise TypeError("approval_registry must be an ApprovalRegistry or None")
        self.approval_registry = approval_registry
        if state_store is not None and not isinstance(state_store, ResearchStateStore):
            raise TypeError("state_store must be a ResearchStateStore or None")
        self.state_store = state_store
        self.total_budget = float(total_budget)
        self.max_questions = max_questions
        self._scheduler_limits = {
            "max_parallel_tasks": max_parallel_tasks,
            "cpu_units": resource_cpu_units,
            "memory_mb": resource_memory_mb,
        }
        # Validate capacity configuration at orchestrator construction time.
        AdaptiveResearchScheduler(**self._scheduler_limits)
        self.sessions: dict[str, ResearchSession] = {}
        self.learning_ledger = ResearchLearningLedger(
            evidence_verifier=evidence_verifier,
        )

    @staticmethod
    def approval_id(
        session_id: str, question: str, action: str, occurrence: int = 1,
    ) -> str:
        """Stable, single-occurrence approval key; action names alone are not approvals."""
        if isinstance(occurrence, bool) or not isinstance(occurrence, int) or occurrence < 1:
            raise ValueError("occurrence must be a positive integer")
        digest = _canonical_digest(question)
        return f"{session_id}:{digest[:16]}:{occurrence}:{action}"

    def build_approval_envelope(
        self,
        session_id: str,
        question: str,
        action: str,
        estimated_cost: float,
        *,
        metadata: Mapping[str, Any] | None = None,
        requires_approval: bool = False,
        evidence_state: str = "UNVERIFIED",
        occurrence: int = 1,
        question_id: str | None = None,
        origin: str = "SEED",
        action_payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Build the exact request digest that an external approval record must bind."""
        session = self._get(session_id)
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question is required")
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action is required")
        if type(requires_approval) is not bool:
            raise ValueError("requires_approval must be a boolean")
        if (isinstance(estimated_cost, bool)
                or not isinstance(estimated_cost, (int, float))
                or not math.isfinite(estimated_cost) or estimated_cost < 0):
            raise ValueError("estimated_cost must be finite and non-negative")
        if not isinstance(evidence_state, str) or not evidence_state.strip():
            raise ValueError("evidence_state must be non-empty")
        if question_id is not None and (
            not isinstance(question_id, str) or not question_id.strip()
        ):
            raise ValueError("question_id must be a non-empty string or None")
        if not isinstance(origin, str) or not origin.strip():
            raise ValueError("origin must be a non-empty string")
        if action_payload is None:
            action_payload = {}
        if not isinstance(action_payload, Mapping):
            raise TypeError("action_payload must be a mapping")
        action_payload_digest = _canonical_digest(dict(action_payload))
        if metadata is None:
            metadata = {}
        allowed = {"requires_external_effect", "sensitive", "irreversible", "physical_world"}
        if not isinstance(metadata, Mapping) or not set(metadata).issubset(allowed):
            raise ValueError("metadata contains unsupported approval fields")
        if any(type(value) is not bool for value in metadata.values()):
            raise ValueError("approval metadata values must be booleans")
        adapter = self.adapters.get(action)
        permissions = adapter.permissions if isinstance(adapter, ToolAdapterSpec) else frozenset()
        flags = {
            "requires_external_effect": bool(metadata.get("requires_external_effect", False)
                                             or "network" in permissions),
            "sensitive": bool(metadata.get("sensitive", False) or "sensitive" in permissions),
            "irreversible": bool(metadata.get("irreversible", False)
                                 or "irreversible" in permissions),
            "physical_world": bool(metadata.get("physical_world", False)
                                   or "physical_world" in permissions),
        }
        request_id = self.approval_id(session_id, question, action, occurrence)
        if isinstance(adapter, ToolAdapterSpec):
            adapter_identity = {
                "kind": "OCI_TYPED_ADAPTER",
                "adapter_id": adapter.adapter_id,
                "version": adapter.version,
                "image": adapter.image,
                "command": list(adapter.command),
                "permissions": sorted(adapter.permissions),
                "environment_digest": _canonical_digest(dict(adapter.environment)),
                "timeout_seconds": float(adapter.timeout_seconds),
                "memory_bytes": adapter.memory_bytes,
                "cpu_count": float(adapter.cpu_count),
                "pids_limit": adapter.pids_limit,
                "tmpfs_bytes": adapter.tmpfs_bytes,
                "max_output_bytes": adapter.max_output_bytes,
                "runtime": adapter.runtime,
            }
        elif callable(adapter):
            adapter_identity = {
                "kind": "PYTHON_CALLABLE_UNPINNED",
                "module": getattr(adapter, "__module__", None),
                "qualname": getattr(adapter, "__qualname__", type(adapter).__qualname__),
            }
        else:
            adapter_identity = {"kind": "ADAPTER_UNAVAILABLE"}
        envelope = {
            "schema": "imia.operational-approval-request.v1",
            "request_id": request_id,
            "session_id": session.session_id,
            "question_id": question_id,
            "question_digest": _canonical_digest(question),
            "origin": origin,
            "action_payload_digest": action_payload_digest,
            "action": action,
            "estimated_cost": float(estimated_cost),
            "evidence_state": evidence_state,
            **flags,
            "requires_approval": requires_approval,
            "adapter": adapter_identity,
        }
        return {
            "request_id": request_id,
            "request_digest": approval_request_digest(envelope),
            "envelope": envelope,
        }

    def create_session(self, session_id: str, seed_questions: list[str]) -> ResearchSession:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id is required")
        if session_id in self.sessions:
            raise ValueError("session_id already exists")
        if not isinstance(seed_questions, list) or not seed_questions or any(
            not isinstance(q, str) or not q.strip() for q in seed_questions
        ):
            raise ValueError("seed_questions must be a non-empty list of non-empty strings")
        normalized = list(dict.fromkeys(q.strip() for q in seed_questions))
        session = ResearchSession(
            session_id=session_id, seed_questions=normalized,
            queue=[{"question": q, "origin": "SEED"} for q in normalized],
            remaining=self.total_budget, question_limit=self.max_questions,
            scheduler=AdaptiveResearchScheduler(**self._scheduler_limits),
        )
        self.sessions[session_id] = session
        self._record(session, "SESSION_CREATED", {"seed_questions": normalized})
        return session

    def run(
        self, session_id: str, *, max_cycles: int = 10,
        approvals: set[str] | None = None,
        approval_record_ids: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        session = self._get(session_id)
        if session.recovery_required or session.state == "RECOVERY_REQUIRED":
            raise PermissionError("session requires an approved recovery decision before running")
        if session.state not in {"CREATED", "PAUSED", "EXHAUSTED", "LIMIT_REACHED"}:
            raise ValueError("session must not already be running")
        if isinstance(max_cycles, bool) or not isinstance(max_cycles, int) or max_cycles < 1:
            raise ValueError("max_cycles must be a positive integer")
        if approvals is not None and (
            not isinstance(approvals, set)
            or any(not isinstance(value, str) for value in approvals)
        ):
            raise ValueError("approvals must be a set of exact approval IDs")
        approved = set(approvals or ())
        if approval_record_ids is not None and (
            not isinstance(approval_record_ids, Mapping)
            or any(not isinstance(key, str) or not isinstance(value, str)
                   for key, value in approval_record_ids.items())
        ):
            raise ValueError("approval_record_ids must map request IDs to approval record IDs")
        record_ids = dict(approval_record_ids or {})
        if (
            session.state == "LIMIT_REACHED"
            and len(session.processed_questions) >= session.question_limit
        ):
            self._record(session, "SESSION_LIMIT_STILL_REACHED", {
                "processed_questions": len(session.processed_questions),
                "question_limit": session.question_limit,
            })
            return self.snapshot(session_id)

        session.state = "RUNNING"
        self._record(session, "SESSION_STARTED", {"max_cycles": max_cycles})
        cycles = 0
        while (session.queue and cycles < max_cycles
               and len(session.processed_questions) < session.question_limit):
            item = session.queue.pop(0)
            question = item["question"]
            if question in session.processed_questions and not item.get("reopen", False):
                continue
            session.processed_questions.append(question)
            cycles += 1
            context = {
                "question": question, "origin": item["origin"], "session_id": session_id,
                **{key: deepcopy(value) for key, value in item.items()
                   if key not in {"question", "origin"}},
            }
            self._record(session, "QUESTION_SELECTED", context)

            exploration = self._invoke(session, "EXPLORE", context, approved, record_ids)
            if not exploration["executed"]:
                continue
            context["exploration"] = exploration["output"]
            self._enqueue_followups(session, question, exploration["output"], "EXPLORE")

            generated = self._invoke(session, "GENERATE_HYPOTHESIS", context, approved, record_ids)
            if not generated["executed"]:
                continue
            context["hypotheses"] = generated["output"]
            self._enqueue_followups(session, question, generated["output"], "HYPOTHESIS")

            for action, context_key, followup_origin in (
                ("FORM_COMPETING_THEORIES", "competing_theories", "COMPETING_THEORY"),
                ("DESIGN_EXPERIMENT", "experiment_design", "EXPERIMENT_DESIGN"),
            ):
                stage = self._invoke(session, action, context, approved, record_ids)
                if stage["executed"]:
                    context[context_key] = stage["output"]
                    self._enqueue_followups(session, question, stage["output"], followup_origin)
                    if action == "DESIGN_EXPERIMENT":
                        experiment = self._invoke(
                            session, "RUN_INTERNAL_EXPERIMENT", context, approved
                        )
                        if experiment["executed"]:
                            context["experiment_result"] = experiment["output"]
                            self._retain(
                                session, "EXPERIMENT_RESULT", question, experiment["output"]
                            )
                            self._enqueue_followups(
                                session, question, experiment["output"], "EXPERIMENT"
                            )

            for action, context_key, record_type, origin in (
                ("INVESTIGATE_CONTRADICTION", "contradiction_investigation",
                 "CONTRADICTION_INVESTIGATION", "CONTRADICTION"),
                ("CROSS_DOMAIN_SEARCH", "cross_domain_results", None, "CROSS_DOMAIN"),
                ("REVISE_HYPOTHESIS", "hypothesis_revision", "HYPOTHESIS_REVISION", "REVISION"),
            ):
                stage = self._invoke(session, action, context, approved, record_ids)
                if stage["executed"]:
                    context[context_key] = stage["output"]
                    if record_type:
                        self._retain(session, record_type, question, stage["output"])
                    self._enqueue_followups(session, question, stage["output"], origin)

            self._record(session, "QUESTION_CYCLE_FINISHED", {
                "question_digest": _canonical_digest(question),
                "available_stages": [key for key in (
                    "exploration", "hypotheses", "competing_theories", "experiment_design",
                    "experiment_result", "contradiction_investigation", "cross_domain_results",
                    "hypothesis_revision",
                ) if key in context],
            })

        if session.queue and len(session.processed_questions) >= session.question_limit:
            session.state = "LIMIT_REACHED"
            terminal_event = "SESSION_LIMIT_REACHED"
        elif session.queue:
            session.state = "PAUSED"
            terminal_event = "SESSION_PAUSED"
        else:
            session.state = "EXHAUSTED"
            terminal_event = "SESSION_EXHAUSTED"
        self._record(session, terminal_event, {
            "processed_questions": len(session.processed_questions),
            "queued_questions": len(session.queue), "spent": session.spent,
            "remaining": session.remaining, "question_limit": session.question_limit,
        })
        return self.snapshot(session_id)

    def register_research_forecast(
        self,
        session_id: str,
        *,
        forecast_id: str,
        candidate_id: str,
        question_id: str,
        action: str,
        predicted_success_probability: float,
        baseline_success_probability: float,
        baseline_id: str,
        predicted_cost: float,
        predicted_information_gain: float,
        predicted_uncertainty_reduction: float,
        predicted_feasibility: float,
        predicted_risk: float,
        forecasted_at: float,
    ) -> dict[str, Any]:
        """Retain a pre-execution forecast for later outcome comparison."""
        session = self._get(session_id)
        forecast = self.learning_ledger.register_forecast(
            forecast_id=forecast_id, session_id=session_id,
            candidate_id=candidate_id, question_id=question_id, action=action,
            predicted_success_probability=predicted_success_probability,
            baseline_success_probability=baseline_success_probability,
            baseline_id=baseline_id, predicted_cost=predicted_cost,
            predicted_information_gain=predicted_information_gain,
            predicted_uncertainty_reduction=predicted_uncertainty_reduction,
            predicted_feasibility=predicted_feasibility, predicted_risk=predicted_risk,
            forecasted_at=forecasted_at,
        )
        if self.state_store is not None:
            self.state_store.put_artifact(
                session_id, f"forecast:{forecast_id}", "RESEARCH_FORECAST", forecast,
            )
        self._record(session, "RESEARCH_FORECAST_REGISTERED", {
            "forecast_id": forecast_id, "candidate_id": candidate_id,
            "forecast_digest": forecast["forecast_digest"],
        })
        return {"forecast": forecast, "session": self.snapshot(session_id)}

    def record_research_outcome(
        self,
        session_id: str,
        *,
        outcome_id: str,
        forecast_id: str,
        status: str,
        actual_cost: float,
        evidence_ref: str,
        evidence_source_id: str,
        evidence_payload: Any,
        evidence_digest: str,
        observed_at: float,
        actual_information_gain: float | None = None,
        actual_uncertainty_reduction: float | None = None,
    ) -> dict[str, Any]:
        """Retain success, failure, abandonment or inconclusive outcome evidence."""
        session = self._get(session_id)
        forecast = self.learning_ledger.forecasts.get(forecast_id)
        if forecast is None or forecast.session_id != session_id:
            raise KeyError("forecast does not belong to this research session")
        outcome = self.learning_ledger.record_outcome(
            outcome_id=outcome_id, forecast_id=forecast_id, status=status,
            actual_cost=actual_cost, evidence_ref=evidence_ref,
            evidence_source_id=evidence_source_id, evidence_payload=evidence_payload,
            evidence_digest=evidence_digest, observed_at=observed_at,
            actual_information_gain=actual_information_gain,
            actual_uncertainty_reduction=actual_uncertainty_reduction,
        )
        if self.state_store is not None:
            self.state_store.put_artifact(
                session_id, f"outcome:{outcome_id}", "RESEARCH_OUTCOME", outcome,
            )
            self.state_store.put_artifact(
                session_id,
                f"outcome-evidence:{outcome_id}",
                "RESEARCH_OUTCOME_EVIDENCE",
                {
                    "evidence_payload": _json_copy(evidence_payload),
                    "evidence_digest": evidence_digest,
                    "evidence_source_id": evidence_source_id,
                },
            )
        self._record(session, "RESEARCH_OUTCOME_RETAINED", {
            "outcome_id": outcome_id, "forecast_id": forecast_id,
            "status": status, "outcome_digest": outcome["outcome_digest"],
            "evidence_ref": evidence_ref, "evidence_digest": evidence_digest,
            "evidence_verified": outcome["evidence_verified"],
            "evidence_verification_status": outcome["evidence_verification_status"],
        })
        return {"outcome": outcome, "learning": self.learning_ledger.report(session_id),
                "session": self.snapshot(session_id)}

    def research_learning_report(self, session_id: str) -> dict[str, Any]:
        self._get(session_id)
        return self.learning_ledger.report(session_id)

    def build_priority_review_envelope(
        self,
        session_id: str,
        action: str,
        proposed_adjustment: float,
        *,
        reason: str,
    ) -> dict[str, Any]:
        """Build the exact digest a human approval record must authorize."""
        self._get(session_id)
        if not isinstance(action, str) or action not in EXPLORATORY_ACTIONS:
            raise ValueError("action must be a registered exploratory action")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason must be non-empty")
        if (
            isinstance(proposed_adjustment, bool)
            or not isinstance(proposed_adjustment, (int, float))
            or not math.isfinite(proposed_adjustment)
            or not -0.25 <= proposed_adjustment <= 0.25
        ):
            raise ValueError("proposed_adjustment must be between -0.25 and 0.25")
        report = self.learning_ledger.report(session_id)
        recommendation = next(
            (item for item in report["priority_recommendations"]
             if item["action"] == action),
            None,
        )
        if (
            recommendation is None
            or recommendation["recommendation"] != "ELIGIBLE_FOR_HUMAN_PRIORITY_REVIEW"
        ):
            raise ValueError("action has not met the minimum scored-outcome threshold")
        report_digest = canonical_digest(report)
        reason_digest = canonical_digest(reason)
        request_fingerprint = canonical_digest({
            "session_id": session_id, "action": action,
            "report_digest": report_digest,
            "proposed_adjustment": float(proposed_adjustment),
            "reason_digest": reason_digest,
        })
        request_id = f"{session_id}:priority:{action}:{request_fingerprint[:16]}"
        envelope = {
            "schema": "imia.human-priority-review.v1",
            "request_id": request_id,
            "session_id": session_id,
            "action": action,
            "current_adjustment": self.learning_ledger.priority_overrides_for_session(
                session_id
            ).get(action, 0.0),
            "proposed_adjustment": float(proposed_adjustment),
            "reason_digest": reason_digest,
            "learning_report_digest": report_digest,
            "scored_outcomes": recommendation["scored_outcomes"],
            "successes": recommendation["successes"],
            "failures": recommendation["failures"],
            "brier_score_model": report["metrics"]["brier_score_model"],
            "brier_score_baseline": report["metrics"]["brier_score_baseline"],
            "approval_required": True,
            "automatic_priority_change": False,
        }
        return {
            "request_id": request_id,
            "request_digest": approval_request_digest(envelope),
            "envelope": envelope,
        }

    def apply_priority_review(
        self,
        session_id: str,
        action: str,
        proposed_adjustment: float,
        *,
        reason: str,
        approval_record_id: str,
    ) -> dict[str, Any]:
        """Apply a bounded priority adjustment only after exact signed approval."""
        session = self._get(session_id)
        if self.approval_registry is None:
            raise PermissionError("an authenticated ApprovalRegistry is required")
        if not isinstance(approval_record_id, str) or not approval_record_id.strip():
            raise ValueError("approval_record_id is required")
        envelope = self.build_priority_review_envelope(
            session_id, action, proposed_adjustment, reason=reason,
        )
        consumed = self.approval_registry.consume(
            approval_record_id,
            request_digest=envelope["request_digest"],
            consumer_id="imia-research-priority-review",
        )
        if consumed.get("allowed") is not True:
            self._record(session, "RESEARCH_PRIORITY_REVIEW_REJECTED", {
                "request_id": envelope["request_id"],
                "approval_record_id": approval_record_id,
                "decision": consumed.get("decision"),
            })
            raise PermissionError(
                f"priority review approval rejected: {consumed.get('decision')}"
            )
        try:
            record = self.learning_ledger._apply_priority_override(
                session_id, action, proposed_adjustment,
                approval_record_id=approval_record_id,
                approval_request_digest=envelope["request_digest"],
                approver_id=consumed["approver_id"],
                reason_digest=envelope["envelope"]["reason_digest"],
                report_digest=envelope["envelope"]["learning_report_digest"],
                approved_at=consumed["consumed_at"],
            )
        except ValueError as exc:
            self._record(session, "RESEARCH_PRIORITY_REVIEW_REJECTED", {
                "request_id": envelope["request_id"],
                "approval_record_id": approval_record_id,
                "decision": "REPORT_CHANGED_AFTER_APPROVAL",
                "error_digest": _canonical_digest(str(exc)),
            })
            raise PermissionError("learning report changed after approval consumption") from exc
        self._record(session, "RESEARCH_PRIORITY_OVERRIDE_APPLIED", record)
        return {
            "priority_review": record,
            "learning": self.learning_ledger.report(session_id),
            "session": self.snapshot(session_id),
        }

    def extend_session_limit(self, session_id: str, new_limit: int) -> dict[str, Any]:
        session = self._get(session_id)
        if isinstance(new_limit, bool) or not isinstance(new_limit, int):
            raise TypeError("new_limit must be an integer")
        if new_limit <= session.question_limit:
            raise ValueError("new_limit must exceed the current question limit")
        session.question_limit = new_limit
        if session.state == "LIMIT_REACHED":
            session.state = "PAUSED"
        self._record(session, "SESSION_LIMIT_EXTENDED", {"new_limit": new_limit})
        return self.snapshot(session_id)

    def _invoke(
        self, session: ResearchSession, action: str, context: dict[str, Any],
        approvals: set[str], approval_record_ids: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        adapter = self.adapters.get(action)
        if adapter is None:
            self._record(session, "ADAPTER_UNAVAILABLE", {"action": action})
            return {"executed": False, "status": "ADAPTER_UNAVAILABLE",
                    "action": action, "output": None}

        try:
            estimated_cost = self._estimate_cost(action, context)
        except (TypeError, ValueError, AttributeError) as exc:
            self._record(session, "INVALID_COST_ESTIMATE", {
                "action": action, "error": f"{type(exc).__name__}: {exc}",
            })
            return {"executed": False, "status": "INVALID_COST_ESTIMATE",
                    "action": action, "output": None}

        flag_names = (
            "requires_external_effect", "sensitive", "irreversible", "physical_world",
        )
        if any(name in context and type(context[name]) is not bool for name in flag_names):
            self._record(session, "INVALID_ACTION_METADATA", {"action": action})
            return {"executed": False, "status": "INVALID_ACTION_METADATA",
                    "action": action, "output": None}

        occurrence = sum(
            1 for processed in session.processed_questions
            if processed == context["question"]
        )
        request_id = self.approval_id(
            session.session_id, context["question"], action, occurrence
        )
        permissions = adapter.permissions if isinstance(adapter, ToolAdapterSpec) else frozenset()
        request = ResearchRequest(
            request_id=request_id, action=action, estimated_cost=estimated_cost,
            evidence_state=str(context.get("evidence_state", "UNVERIFIED")),
            requires_external_effect=(
                context.get("requires_external_effect", False) or "network" in permissions
            ),
            sensitive=context.get("sensitive", False) or "sensitive" in permissions,
            irreversible=context.get("irreversible", False) or "irreversible" in permissions,
            physical_world=context.get("physical_world", False) or "physical_world" in permissions,
            requires_approval=context.get("requires_approval", False),
        )
        reserved_cost = session.scheduler.reserved_cost if session.scheduler else 0.0
        available_budget = session.remaining - reserved_cost
        if estimated_cost > available_budget:
            decision = {
                "allowed": False, "decision": "SESSION_BUDGET_EXCEEDED",
                "errors": ["estimated cost exceeds unreserved remaining session budget"],
            }
        else:
            approval_receipt = None
            if self.approval_registry is None:
                decision = evaluate_research_request(
                    request, self.policy, approval_granted=request_id in approvals,
                )
                if request_id in approvals and decision.get("allowed"):
                    approval_receipt = {
                        "mode": "LEGACY_ID_ONLY", "request_id": request_id,
                    }
            else:
                # Evaluate all non-approval policy gates first. Never consume a valid
                # approval record for a request that would still be denied.
                decision = evaluate_research_request(
                    request, self.policy, approval_granted=False,
                )
                record_id = (approval_record_ids or {}).get(request_id)
                if decision["decision"] == "APPROVAL_REQUIRED" and record_id:
                    envelope = self.build_approval_envelope(
                        session.session_id, context["question"], action, estimated_cost,
                        metadata={name: context.get(name, False) for name in (
                            "requires_external_effect", "sensitive", "irreversible",
                            "physical_world",
                        )},
                        requires_approval=request.requires_approval,
                        evidence_state=request.evidence_state,
                        occurrence=occurrence,
                        question_id=context.get("question_id"),
                        origin=context.get("origin", "UNKNOWN"),
                        action_payload={
                            key: value for key, value in context.items()
                            if key not in {
                                "question", "question_id", "session_id", "origin",
                                "cost_estimates", "evidence_state", "requires_approval",
                                "requires_external_effect", "sensitive", "irreversible",
                                "physical_world",
                            }
                        },
                    )
                    consumed = self.approval_registry.consume(
                        record_id, request_digest=envelope["request_digest"],
                        consumer_id="imia-orchestrator",
                    )
                    if not consumed["allowed"]:
                        self._record(session, "APPROVAL_RECORD_REJECTED", {
                            "request_id": request_id, "approval_id": record_id,
                            "decision": consumed["decision"],
                        })
                    else:
                        approval_receipt = {
                            "mode": "SIGNED_SINGLE_USE_RECORD",
                            "approval_id": record_id,
                            "approver_id": consumed["approver_id"],
                            "request_digest": envelope["request_digest"],
                        }
                    decision = evaluate_research_request(
                        request, self.policy, approval_granted=consumed["allowed"],
                    )
        if not decision.get("allowed"):
            self._record(session, "ACTION_BLOCKED", {
                "action": action, "decision": decision["decision"],
                "request_id": request_id, "estimated_cost": estimated_cost,
            })
            return {"executed": False, "status": decision["decision"],
                    "action": action, "policy": decision, "output": None}

        provenance = None
        try:
            if isinstance(adapter, ToolAdapterSpec):
                tool_result = execute_tool_adapter(adapter, deepcopy(context))
                provenance = tool_result.provenance
                if tool_result.status != "COMPLETED":
                    self._record(session, "TOOL_ADAPTER_FAILED", {
                        "action": action, "request_id": request_id,
                        "status": tool_result.status, "provenance": provenance,
                        "approval_receipt": approval_receipt,
                    })
                    self._retain(session, "FAILED_EXPERIMENT_OR_ADAPTER", context["question"], {
                        "action": action, "status": tool_result.status,
                        "provenance": provenance,
                        "approval_receipt": approval_receipt,
                    })
                    return {"executed": False, "status": tool_result.status,
                            "action": action, "provenance": provenance, "output": None}
                output = tool_result.output
            else:
                output = adapter(deepcopy(context))
            output_snapshot = _json_copy(output)
            output_digest = _canonical_digest(output_snapshot)
        except Exception as exc:  # noqa: BLE001 - adapter failures are retained, not propagated
            error = f"{type(exc).__name__}: {exc}"
            self._retain(session, "FAILED_EXPERIMENT_OR_ADAPTER", context["question"], {
                "action": action, "error": error,
                "approval_receipt": approval_receipt,
            })
            self._record(session, "ADAPTER_FAILED", {
                "action": action, "error_digest": _canonical_digest(error),
                "approval_receipt": approval_receipt,
            })
            return {"executed": False, "status": "ADAPTER_FAILED",
                    "action": action, "error": error, "output": None}

        session.spent += estimated_cost
        session.remaining -= estimated_cost
        self._record(session, "ACTION_EXECUTED", {
            "action": action, "request_id": request_id,
            "estimated_cost": estimated_cost, "output_digest": output_digest,
            "adapter_provenance": provenance,
            "approval_receipt": approval_receipt,
        })
        return {"executed": True, "status": "EXECUTED",
                "action": action, "output": output_snapshot}

    @staticmethod
    def _estimate_cost(action: str, context: dict[str, Any]) -> float:
        estimates = context.get("cost_estimates", {})
        if not isinstance(estimates, Mapping):
            raise TypeError("cost_estimates must be a mapping")
        value = estimates.get(action, 0.0)
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or value < 0):
            raise ValueError(f"invalid cost estimate for {action}")
        return float(value)

    def _enqueue_followups(
        self, session: ResearchSession, parent: str, output: Any, origin: str,
    ) -> None:
        if not isinstance(output, Mapping):
            return
        for field_name in ("new_questions", "follow_up_questions", "unexplored_questions"):
            values = output.get(field_name, [])
            if not isinstance(values, list):
                continue
            for value in values:
                if isinstance(value, str) and value.strip():
                    question = value.strip()
                    if (question not in session.processed_questions
                            and all(queued["question"] != question for queued in session.queue)):
                        session.queue.append({
                            "question": question, "origin": origin,
                            "parent_question": parent,
                        })
                        self._record(session, "FOLLOW_UP_QUEUED", {
                            "question_digest": _canonical_digest(question),
                            "parent_digest": _canonical_digest(parent), "origin": origin,
                        })

    def _retain(
        self, session: ResearchSession, record_type: str, question: str, output: Any,
    ) -> None:
        snapshot = _json_copy(output)
        record = {
            "record_type": record_type, "question": question, "output": snapshot,
            "output_digest": _canonical_digest(snapshot),
        }
        if self.state_store is not None:
            self.state_store.put_artifact(
                session.session_id,
                f"result:{len(session.results)}:{record['output_digest']}",
                record_type,
                record,
            )
        session.results.append(record)
        self._record(session, "RESULT_RETAINED", {
            "record_type": record_type, "question_digest": _canonical_digest(question),
            "output_digest": record["output_digest"],
        })

    def reopen_question(
        self, session_id: str, question: str, *, reason: str, evidence_ref: str,
    ) -> dict[str, Any]:
        """Queue a previously processed question; evidence authenticity is external."""
        session = self._get(session_id)
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question is required")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason is required")
        if not isinstance(evidence_ref, str) or not evidence_ref.strip():
            raise ValueError("evidence_ref is required")
        if session.state not in {"CREATED", "PAUSED", "EXHAUSTED", "LIMIT_REACHED"}:
            raise ValueError("session cannot be reopened while running")
        normalized = question.strip()
        if any(item["question"] == normalized and item.get("reopen", False)
               for item in session.queue):
            return {"queued": False, "decision": "ALREADY_QUEUED"}
        session.queue.append({
            "question": normalized, "origin": "NEW_EVIDENCE", "reopen": True,
            "reopen_reason": reason.strip(), "new_evidence_ref": evidence_ref.strip(),
        })
        session.state = "PAUSED"
        self._record(session, "QUESTION_REOPENED_BY_NEW_EVIDENCE", {
            "question_digest": _canonical_digest(normalized),
            "reason_digest": _canonical_digest(reason.strip()),
            "evidence_ref": evidence_ref.strip(),
        })
        return {"queued": True, "decision": "REOPENED"}

    def run_planned_actions(
        self,
        session_id: str,
        question_id: str,
        question: str,
        candidates: list[ResearchCandidate],
        *,
        max_actions: int = 5,
        max_risk: float = 0.8,
        approvals: set[str] | None = None,
        action_metadata: Mapping[str, Mapping[str, Any]] | None = None,
        approval_record_ids: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        """Plan and execute one research question through the existing policy gate.

        Candidate estimates are supplied by the caller. Selection is not execution:
        selected actions still pass adapter availability, resource and exact-approval
        checks. Results and plan rationale are retained in the session event chain.
        """
        session = self._get(session_id)
        if session.state not in {"CREATED", "PAUSED", "EXHAUSTED", "LIMIT_REACHED"}:
            raise ValueError("session must not already be running")
        if not isinstance(question_id, str) or not question_id.strip():
            raise ValueError("question_id is required")
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question is required")
        if not isinstance(candidates, list) or any(
            not isinstance(candidate, ResearchCandidate) for candidate in candidates
        ):
            raise TypeError("candidates must be a list of ResearchCandidate values")
        if any(candidate.question_id != question_id for candidate in candidates):
            raise ValueError("all candidates must belong to the supplied question_id")
        if approvals is not None and (
            not isinstance(approvals, set)
            or any(not isinstance(value, str) for value in approvals)
        ):
            raise ValueError("approvals must be a set of exact approval IDs")
        if action_metadata is not None and not isinstance(action_metadata, Mapping):
            raise TypeError("action_metadata must be a mapping")
        approved = set(approvals or ())
        if approval_record_ids is not None and (
            not isinstance(approval_record_ids, Mapping)
            or any(not isinstance(key, str) or not isinstance(value, str)
                   for key, value in approval_record_ids.items())
        ):
            raise ValueError("approval_record_ids must map request IDs to approval record IDs")
        record_ids = dict(approval_record_ids or {})
        reserved_cost = session.scheduler.reserved_cost if session.scheduler else 0.0
        available_for_plan = max(0.0, session.remaining - reserved_cost)
        plan = plan_research_actions(
            candidates, available_budget=available_for_plan,
            max_actions=max_actions, max_risk=max_risk,
            approved_priority_overrides=self.learning_ledger.priority_overrides_for_session(
                session_id
            ),
        )
        if len(session.processed_questions) >= session.question_limit:
            session.state = "LIMIT_REACHED"
            self._record(session, "SESSION_LIMIT_REACHED", {
                "processed_questions": len(session.processed_questions),
                "question_limit": session.question_limit,
            })
            return {"plan": plan, "executed": [], "blocked": [],
                    "session": self.snapshot(session_id)}

        queued_item = next(
            (item for item in session.queue if item.get("question") == question),
            None,
        )
        if queued_item is not None:
            session.queue.remove(queued_item)
        session.state = "RUNNING"
        session.processed_questions.append(question)
        occurrence = sum(1 for value in session.processed_questions if value == question)
        self._record(session, "PLANNED_QUESTION_SELECTED", {
            "question_id": question_id, "question_digest": _canonical_digest(question),
            "occurrence": occurrence,
            "origin": (
                queued_item.get("origin", "EXPLICIT_PLAN")
                if queued_item else "EXPLICIT_PLAN"
            ),
        })
        self._record(session, "RESEARCH_PLAN_CREATED", {
            "question_id": question_id, "question_digest": _canonical_digest(question),
            "plan": plan,
        })

        executed = []
        blocked = []
        metadata_by_id = action_metadata or {}
        for selected in plan["selected"]:
            candidate = next(
                item for item in candidates if item.candidate_id == selected["candidate_id"]
            )
            request_id = self.approval_id(
                session_id, question, candidate.action, occurrence
            )
            approval_supplied = (
                request_id in record_ids if self.approval_registry is not None
                else request_id in approved
            )
            if candidate.requires_approval and not approval_supplied:
                decision = {
                    "candidate_id": candidate.candidate_id,
                    "action": candidate.action,
                    "request_id": request_id,
                    "decision": "PLANNER_APPROVAL_REQUIRED",
                }
                blocked.append(decision)
                self._record(session, "ACTION_BLOCKED", decision)
                continue

            metadata = metadata_by_id.get(candidate.candidate_id, {})
            allowed_metadata_fields = {
                "requires_external_effect", "sensitive", "irreversible", "physical_world",
            }
            if (
                not isinstance(metadata, Mapping)
                or not set(metadata).issubset(allowed_metadata_fields)
                or any(type(value) is not bool for value in metadata.values())
            ):
                decision = {
                    "candidate_id": candidate.candidate_id,
                    "action": candidate.action,
                    "decision": "INVALID_ACTION_METADATA",
                }
                blocked.append(decision)
                self._record(session, "ACTION_BLOCKED", decision)
                continue
            context = {
                "question": question,
                "question_id": question_id,
                "origin": "EVIDENCE_AWARE_PLANNER",
                "session_id": session_id,
                "requires_approval": candidate.requires_approval,
                **dict(metadata),
                "cost_estimates": {candidate.action: candidate.estimated_cost},
            }
            result = self._invoke(session, candidate.action, context, approved, record_ids)
            action_record = {
                "candidate_id": candidate.candidate_id,
                "action": candidate.action,
                "request_id": request_id,
                "status": result["status"],
            }
            if result["executed"]:
                self._retain(session, "PLANNED_ACTION_RESULT", question, {
                    "candidate_id": candidate.candidate_id,
                    "action": candidate.action,
                    "output": result["output"],
                })
                self._enqueue_followups(
                    session, question, result["output"], candidate.action
                )
                executed.append(action_record)
            else:
                blocked.append(action_record)

        if session.queue and len(session.processed_questions) >= session.question_limit:
            session.state = "LIMIT_REACHED"
        elif session.queue:
            session.state = "PAUSED"
        else:
            session.state = "EXHAUSTED"
        self._record(session, "RESEARCH_PLAN_EXECUTION_FINISHED", {
            "question_id": question_id,
            "executed_candidate_ids": [item["candidate_id"] for item in executed],
            "blocked_candidate_ids": [item["candidate_id"] for item in blocked],
            "spent": session.spent, "remaining": session.remaining,
            "session_state": session.state,
        })
        return {
            "plan": plan, "executed": executed, "blocked": blocked,
            "session": self.snapshot(session_id),
        }

    def submit_research_tasks(
        self, session_id: str, tasks: list[ResearchTaskSpec],
    ) -> dict[str, Any]:
        """Register a dependency-checked task batch and schedule available work.

        Task scheduling reserves session budget and declared CPU/memory capacity.
        It does not execute tools; a worker must explicitly start and settle tasks.
        """
        session = self._get(session_id)
        if session.scheduler is None:
            raise RuntimeError("session scheduler is unavailable")
        if not isinstance(tasks, list) or any(
            not isinstance(task, ResearchTaskSpec) for task in tasks
        ):
            raise TypeError("tasks must be a list of ResearchTaskSpec values")
        task_ids = session.scheduler.submit_many(tasks)
        self._record(session, "RESEARCH_TASKS_SUBMITTED", {
            "task_ids": task_ids,
            "scheduler_audit_valid": session.scheduler.audit_is_valid(),
        })
        return self.schedule_research_tasks(session_id)

    def schedule_research_tasks(self, session_id: str) -> dict[str, Any]:
        session = self._get(session_id)
        if session.scheduler is None:
            raise RuntimeError("session scheduler is unavailable")
        schedule = session.scheduler.schedule(
            available_budget=max(0.0, session.remaining),
        )
        self._record(session, "RESEARCH_SCHEDULE_COMPUTED", {
            "assigned_task_ids": [item["task_id"] for item in schedule["assigned"]],
            "deferred": schedule["deferred"],
            "reserved_cost": schedule["reserved_cost"],
            "remaining_budget": session.remaining,
        })
        return {
            "schedule": schedule,
            "session": self.snapshot(session_id),
        }

    def start_research_task(self, session_id: str, task_id: str) -> dict[str, Any]:
        session = self._get(session_id)
        if session.scheduler is None:
            raise RuntimeError("session scheduler is unavailable")
        result = session.scheduler.start(task_id)
        self._record(session, "RESEARCH_TASK_STARTED", {
            "task_id": task_id, "attempt": result["attempts"],
        })
        return result

    def complete_research_task(
        self, session_id: str, task_id: str, *, actual_cost: float,
    ) -> dict[str, Any]:
        session = self._get(session_id)
        if session.scheduler is None:
            raise RuntimeError("session scheduler is unavailable")
        result = session.scheduler.complete(task_id, actual_cost=actual_cost)
        session.spent += float(actual_cost)
        session.remaining -= float(actual_cost)
        self._record(session, "RESEARCH_TASK_SETTLED", {
            "task_id": task_id, "status": result["status"],
            "actual_cost": float(actual_cost),
            "budget_overrun": session.remaining < -1e-12,
        })
        return {"task": result, "session": self.snapshot(session_id)}

    def fail_research_task(
        self, session_id: str, task_id: str, *, actual_cost: float,
        error: str, retryable: bool = True,
    ) -> dict[str, Any]:
        session = self._get(session_id)
        if session.scheduler is None:
            raise RuntimeError("session scheduler is unavailable")
        result = session.scheduler.fail(
            task_id, actual_cost=actual_cost, error=error, retryable=retryable,
        )
        session.spent += float(actual_cost)
        session.remaining -= float(actual_cost)
        self._record(session, "RESEARCH_TASK_FAILED", {
            "task_id": task_id, "status": result["status"],
            "actual_cost": float(actual_cost),
            "budget_overrun": session.remaining < -1e-12,
        })
        return {"task": result, "session": self.snapshot(session_id)}

    def cancel_research_task(
        self, session_id: str, task_id: str, *, reason: str,
    ) -> dict[str, Any]:
        session = self._get(session_id)
        if session.scheduler is None:
            raise RuntimeError("session scheduler is unavailable")
        result = session.scheduler.cancel(task_id, reason=reason)
        self._record(session, "RESEARCH_TASK_CANCELLATION", {
            "task_id": task_id, "status": result["status"],
        })
        return {"task": result, "session": self.snapshot(session_id)}

    def confirm_research_task_cancelled(
        self, session_id: str, task_id: str, *, actual_cost: float,
    ) -> dict[str, Any]:
        session = self._get(session_id)
        if session.scheduler is None:
            raise RuntimeError("session scheduler is unavailable")
        result = session.scheduler.confirm_cancelled(task_id, actual_cost=actual_cost)
        session.spent += float(actual_cost)
        session.remaining -= float(actual_cost)
        self._record(session, "RESEARCH_TASK_CANCELLED", {
            "task_id": task_id, "actual_cost": float(actual_cost),
            "budget_overrun": session.remaining < -1e-12,
        })
        return {"task": result, "session": self.snapshot(session_id)}

    def recover_research_task(
        self, session_id: str, task_id: str, *, actual_cost: float,
        reason: str, retryable: bool = True,
    ) -> dict[str, Any]:
        session = self._get(session_id)
        if session.scheduler is None:
            raise RuntimeError("session scheduler is unavailable")
        result = session.scheduler.recover_interrupted(
            task_id, actual_cost=actual_cost, reason=reason, retryable=retryable,
        )
        session.spent += float(actual_cost)
        session.remaining -= float(actual_cost)
        self._record(session, "RESEARCH_TASK_RECOVERED", {
            "task_id": task_id, "status": result["status"],
            "actual_cost": float(actual_cost),
            "budget_overrun": session.remaining < -1e-12,
        })
        return {"task": result, "session": self.snapshot(session_id)}

    def checkpoint_session(
        self,
        session_id: str,
        *,
        created_at: float,
    ) -> dict[str, Any]:
        """Atomically persist a safe-boundary checkpoint and its event-chain marker."""
        session = self._get(session_id)
        if self.state_store is None:
            raise RuntimeError("durable ResearchStateStore is required for session checkpoints")
        if session.recovery_required or session.state == "RECOVERY_REQUIRED":
            raise PermissionError("cannot checkpoint a session requiring recovery")
        if session.state not in {"CREATED", "PAUSED", "EXHAUSTED", "LIMIT_REACHED", "ABANDONED"}:
            raise ValueError("checkpoints are permitted only at non-running session boundaries")
        if session.scheduler is not None and not session.scheduler.audit_is_valid():
            raise ValueError("scheduler audit is invalid; refusing session checkpoint")
        durable_events = self.state_store.events(session_id)
        checkpoint_payload = {
            "schema": "imia.research-session-checkpoint.v2",
            "session": {
                "session_id": session.session_id,
                "seed_questions": list(session.seed_questions),
                "state": session.state,
                "results": _json_copy(session.results),
                "queue": _json_copy(session.queue),
                "processed_questions": list(session.processed_questions),
                "spent": float(session.spent),
                "remaining": float(session.remaining),
                "question_limit": session.question_limit,
            },
            "scheduler": session.scheduler.snapshot() if session.scheduler is not None else None,
            "learning_ledger": self.learning_ledger.snapshot(session_id),
            "orchestrator_config": {
                "total_budget": self.total_budget,
                "max_questions": self.max_questions,
                "scheduler_limits": dict(self._scheduler_limits),
            },
        }
        payload_digest = _canonical_digest(checkpoint_payload)
        if len(durable_events) == len(session.events) + 1:
            if any(
                durable["event_digest"] != memory["event_digest"]
                for durable, memory in zip(durable_events[:-1], session.events)
            ):
                raise ValueError("in-memory and durable event histories differ; refusing checkpoint")
            latest = self.state_store.latest_checkpoint(session_id)
            if (
                durable_events[-1]["event_type"] == "SESSION_CHECKPOINT_COMMITTED"
                and latest is not None
                and latest["payload_digest"] == payload_digest
                and durable_events[-1]["event_digest"] == latest["event_digest"]
            ):
                session.events.append(durable_events[-1])
                return {
                    "checkpoint": {
                        "checkpoint_id": latest["checkpoint_id"],
                        "event_sequence": latest["event_sequence"],
                        "event_digest": latest["event_digest"],
                        "payload_digest": latest["payload_digest"],
                        "created_at": latest["created_at"],
                        "decision": "ALREADY_STORED",
                    },
                    "session": self.snapshot(session_id),
                }
            raise ValueError("durable event exists after in-memory state; refusing checkpoint")
        if len(durable_events) != len(session.events):
            raise ValueError("in-memory and durable event counts differ; refusing checkpoint")
        if any(
            durable["event_digest"] != memory["event_digest"]
            for durable, memory in zip(durable_events, session.events)
        ):
            raise ValueError("in-memory and durable event histories differ; refusing checkpoint")
        result = self.state_store.commit_checkpoint(
            session_id, checkpoint_payload, created_at=created_at,
        )
        event = result["event"]
        if event["sequence"] == len(session.events):
            session.events.append(event)
        elif not (
            event["sequence"] == len(session.events) - 1
            and session.events[-1]["event_digest"] == event["event_digest"]
        ):
            raise ValueError("checkpoint event sequence does not follow in-memory session history")
        return {
            "checkpoint": {
                "checkpoint_id": result["checkpoint_id"],
                "event_sequence": result["event_sequence"],
                "event_digest": event["event_digest"],
                "payload_digest": result["payload_digest"],
                "created_at": result["created_at"],
                "decision": result["decision"],
            },
            "session": self.snapshot(session_id),
        }

    def restore_session(
        self,
        session_id: str,
        *,
        evidence_verifier: Callable[[dict[str, Any]], bool] | None = None,
    ) -> dict[str, Any]:
        """Restore inert state; require an approved decision for interrupted work."""
        if self.state_store is None:
            raise RuntimeError("durable ResearchStateStore is required for session restore")
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id is required")
        if session_id in self.sessions:
            raise ValueError("session already exists in this orchestrator")
        durable = self.state_store.snapshot(session_id)
        if durable["audit_valid"] is not True:
            raise ValueError("durable session audit is invalid; refusing restore")
        checkpoint = self.state_store.latest_checkpoint(session_id)
        if checkpoint is None:
            raise ValueError("no durable session checkpoint exists")
        payload = checkpoint["payload"]
        if payload.get("schema") != "imia.research-session-checkpoint.v2":
            raise ValueError("unsupported session checkpoint schema")
        stored = payload.get("session")
        config = payload.get("orchestrator_config")
        if not isinstance(stored, Mapping) or not isinstance(config, Mapping):
            raise TypeError("session checkpoint is missing required state objects")
        if stored.get("session_id") != session_id:
            raise ValueError("checkpoint session ID binding is invalid")
        if (
            config.get("total_budget") != self.total_budget
            or config.get("max_questions") != self.max_questions
            or dict(config.get("scheduler_limits", {})) != self._scheduler_limits
        ):
            raise ValueError("orchestrator configuration differs from checkpoint")
        seed_questions = stored.get("seed_questions")
        queue = stored.get("queue")
        processed = stored.get("processed_questions")
        results = stored.get("results")
        if not isinstance(seed_questions, list) or not seed_questions or any(
            not isinstance(item, str) or not item.strip() for item in seed_questions
        ):
            raise ValueError("checkpoint seed questions are invalid")
        if not isinstance(queue, list) or any(
            not isinstance(item, Mapping)
            or not isinstance(item.get("question"), str)
            or not item.get("question", "").strip()
            or not isinstance(item.get("origin"), str)
            or not item.get("origin", "").strip()
            for item in queue
        ):
            raise ValueError("checkpoint research queue is invalid")
        if not isinstance(processed, list) or any(
            not isinstance(item, str) or not item.strip() for item in processed
        ):
            raise ValueError("checkpoint processed questions are invalid")
        if not isinstance(results, list) or any(not isinstance(item, Mapping) for item in results):
            raise ValueError("checkpoint results must be a list of objects")
        for result in results:
            output = result.get("output")
            if result.get("output_digest") != _canonical_digest(output):
                raise ValueError("checkpoint result output digest is invalid")
        state = stored.get("state")
        allowed_states = {"CREATED", "PAUSED", "EXHAUSTED", "LIMIT_REACHED", "ABANDONED"}
        if state not in allowed_states and state != "RUNNING":
            raise ValueError("checkpoint session state is unsupported")
        spent = stored.get("spent")
        remaining = stored.get("remaining")
        question_limit = stored.get("question_limit")
        for name, value in (("spent", spent), ("remaining", remaining)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f"checkpoint {name} must be finite and non-negative")
        if (
            isinstance(question_limit, bool)
            or not isinstance(question_limit, int)
            or question_limit < 1
        ):
            raise ValueError("checkpoint question_limit must be a positive integer")
        if not math.isclose(float(spent) + float(remaining), self.total_budget, rel_tol=0.0, abs_tol=1e-8):
            raise ValueError("checkpoint budget counters do not reconcile to total_budget")

        scheduler_snapshot = payload.get("scheduler")
        scheduler = (
            AdaptiveResearchScheduler.from_snapshot(scheduler_snapshot)
            if scheduler_snapshot is not None else None
        )
        learning_snapshot = payload.get("learning_ledger")
        if not isinstance(learning_snapshot, Mapping):
            raise TypeError("checkpoint learning ledger is missing")
        durable_artifacts = {
            item["artifact_id"]: item for item in self.state_store.artifacts(session_id)
        }
        for forecast in learning_snapshot.get("forecasts", []):
            if not isinstance(forecast, Mapping):
                raise TypeError("checkpoint forecast record is invalid")
            forecast_id = forecast.get("forecast_id")
            artifact = durable_artifacts.get(f"forecast:{forecast_id}")
            if (
                artifact is None
                or artifact["artifact_type"] != "RESEARCH_FORECAST"
                or artifact["payload_digest"] != _artifact_digest(
                    f"forecast:{forecast_id}", "RESEARCH_FORECAST", dict(forecast),
                )
                or artifact["payload"] != dict(forecast)
            ):
                raise ValueError(
                    f"durable forecast artifact is missing or mismatched for {forecast_id!r}"
                )
        for outcome in learning_snapshot.get("outcomes", []):
            if not isinstance(outcome, Mapping):
                raise TypeError("checkpoint outcome record is invalid")
            outcome_id = outcome.get("outcome_id")
            artifact = durable_artifacts.get(f"outcome:{outcome_id}")
            if (
                artifact is None
                or artifact["artifact_type"] != "RESEARCH_OUTCOME"
                or artifact["payload_digest"] != _artifact_digest(
                    f"outcome:{outcome_id}", "RESEARCH_OUTCOME", dict(outcome),
                )
                or artifact["payload"] != dict(outcome)
            ):
                raise ValueError(
                    f"durable outcome artifact is missing or mismatched for {outcome_id!r}"
                )
        for index, result in enumerate(results):
            artifact_id = f"result:{index}:{result['output_digest']}"
            artifact = durable_artifacts.get(artifact_id)
            if (
                artifact is None
                or artifact["artifact_type"] != result["record_type"]
                or artifact["payload_digest"] != _artifact_digest(
                    artifact_id, result["record_type"], dict(result),
                )
                or artifact["payload"] != dict(result)
            ):
                raise ValueError(f"durable result artifact is missing or mismatched at index {index}")
        evidence_payloads = learning_snapshot.get("evidence_payloads", {})
        learning_outcomes = learning_snapshot.get("outcomes", [])
        if not isinstance(evidence_payloads, Mapping) or not isinstance(learning_outcomes, list):
            raise TypeError("checkpoint learning evidence payloads and outcomes are invalid")
        for outcome in learning_outcomes:
            if not isinstance(outcome, Mapping):
                raise TypeError("checkpoint outcome record is invalid")
            forecast_id = outcome.get("forecast_id")
            outcome_id = outcome.get("outcome_id")
            if not isinstance(forecast_id, str) or not isinstance(outcome_id, str):
                raise TypeError("checkpoint outcome identity is invalid")
            artifact = durable_artifacts.get(f"outcome-evidence:{outcome_id}")
            evidence_payload = evidence_payloads.get(forecast_id)
            expected_artifact = {
                "evidence_payload": evidence_payload,
                "evidence_digest": outcome.get("evidence_digest"),
                "evidence_source_id": outcome.get("evidence_source_id"),
            }
            if (
                artifact is None
                or artifact["artifact_type"] != "RESEARCH_OUTCOME_EVIDENCE"
                or artifact["payload_digest"] != _artifact_digest(
                    f"outcome-evidence:{outcome_id}",
                    "RESEARCH_OUTCOME_EVIDENCE", expected_artifact,
                )
                or artifact["payload"] != expected_artifact
            ):
                raise ValueError(
                    f"durable evidence artifact is missing or mismatched for outcome {outcome_id!r}"
                )
        # Validate the ledger before mutating this orchestrator.
        restored_ledger = ResearchLearningLedger.from_snapshot(
            learning_snapshot,
            evidence_verifier=(
                self.learning_ledger._evidence_verifier
                if evidence_verifier is None else evidence_verifier
            ),
        )
        for forecast in restored_ledger.forecasts.values():
            if forecast.session_id != session_id:
                raise ValueError("checkpoint learning forecast belongs to another session")
        all_events = self.state_store.events(session_id)
        checkpoint_sequence = checkpoint["event_sequence"]
        if checkpoint_sequence >= len(all_events):
            raise ValueError("checkpoint event sequence is outside the durable event chain")
        if all_events[checkpoint_sequence]["event_digest"] != checkpoint["event_digest"]:
            raise ValueError("checkpoint event digest does not match durable event chain")
        uncheckpointed = all_events[checkpoint_sequence + 1:]
        interrupted_tasks = [
            task_id for task_id, task in (scheduler.tasks.items() if scheduler else [])
            if task.status == "INTERRUPTED"
        ]
        recovery_required = bool(
            uncheckpointed or interrupted_tasks or state == "RUNNING"
        )
        recovery_details = {
            "checkpoint_id": checkpoint["checkpoint_id"],
            "checkpoint_event_sequence": checkpoint_sequence,
            "uncheckpointed_events": [
                {
                    "sequence": event["sequence"],
                    "event_type": event["event_type"],
                    "event_digest": event["event_digest"],
                }
                for event in uncheckpointed
            ],
            "interrupted_task_ids": interrupted_tasks,
            "checkpointed_state": state,
        }
        restored_state = "RECOVERY_REQUIRED" if recovery_required else state
        session = ResearchSession(
            session_id=session_id,
            seed_questions=list(seed_questions),
            state=restored_state,
            results=_json_copy(results),
            queue=_json_copy(queue),
            processed_questions=list(processed),
            events=_json_copy(all_events),
            spent=float(spent),
            remaining=float(remaining),
            question_limit=question_limit,
            scheduler=scheduler,
            recovery_required=recovery_required,
            recovery_details=recovery_details if recovery_required else {},
        )
        self.learning_ledger.merge_ledger(restored_ledger)
        self.sessions[session_id] = session
        return self.snapshot(session_id)

    def build_recovery_approval_envelope(
        self,
        session_id: str,
        *,
        decision: str,
        reason: str,
    ) -> dict[str, Any]:
        session = self._get(session_id)
        if not session.recovery_required or session.state != "RECOVERY_REQUIRED":
            raise ValueError("session does not require recovery")
        if decision not in {"RESUME_FROM_CHECKPOINT", "ABANDON_SESSION"}:
            raise ValueError("decision must be RESUME_FROM_CHECKPOINT or ABANDON_SESSION")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("recovery reason must be non-empty")
        details_digest = _canonical_digest(session.recovery_details)
        envelope = {
            "schema": "imia.session-recovery-approval.v1",
            "session_id": session_id,
            "checkpoint_id": session.recovery_details["checkpoint_id"],
            "decision": decision,
            "recovery_details_digest": details_digest,
            "reason_digest": _canonical_digest(reason.strip()),
            "interrupted_task_ids": list(session.recovery_details["interrupted_task_ids"]),
            "uncheckpointed_event_digests": [
                item["event_digest"]
                for item in session.recovery_details["uncheckpointed_events"]
            ],
            "approval_required": True,
            "automatic_resume": False,
        }
        request_id = f"{session_id}:recovery:{_canonical_digest(envelope)[:20]}"
        envelope["request_id"] = request_id
        return {
            "request_id": request_id,
            "request_digest": approval_request_digest(envelope),
            "envelope": envelope,
        }

    def resolve_session_recovery(
        self,
        session_id: str,
        *,
        decision: str,
        reason: str,
        approval_record_id: str,
    ) -> dict[str, Any]:
        session = self._get(session_id)
        if self.approval_registry is None:
            raise PermissionError("authenticated ApprovalRegistry is required for session recovery")
        if not isinstance(approval_record_id, str) or not approval_record_id.strip():
            raise ValueError("approval_record_id is required")
        recovery_details = _json_copy(session.recovery_details)
        envelope = self.build_recovery_approval_envelope(
            session_id, decision=decision, reason=reason,
        )
        consumed = self.approval_registry.consume(
            approval_record_id,
            request_digest=envelope["request_digest"],
            consumer_id="imia-session-recovery",
        )
        if consumed.get("allowed") is not True:
            self._record(session, "SESSION_RECOVERY_APPROVAL_REJECTED", {
                "approval_record_id": approval_record_id,
                "decision": consumed.get("decision"),
                "request_id": envelope["request_id"],
                "request_digest": envelope["request_digest"],
                "recovery_details_digest": _canonical_digest(recovery_details),
            })
            raise PermissionError(f"session recovery approval rejected: {consumed.get('decision')}")
        session.recovery_required = False
        session.recovery_details = {}
        session.state = "PAUSED" if decision == "RESUME_FROM_CHECKPOINT" else "ABANDONED"
        self._record(session, "SESSION_RECOVERY_DECIDED", {
            "decision": decision,
            "reason_digest": _canonical_digest(reason.strip()),
            "approval_record_id": approval_record_id,
            "approver_id": consumed["approver_id"],
            "request_digest": envelope["request_digest"],
            "consumed_at": consumed["consumed_at"],
            "recovery_details": recovery_details,
            "recovery_details_digest": _canonical_digest(recovery_details),
            "approval_envelope": envelope["envelope"],
        })
        return self.snapshot(session_id)

    def assurance_dashboard(
        self,
        session_id: str,
        *,
        cycle_assurance: Mapping[str, Any] | None = None,
        approval_registry_snapshot: Mapping[str, Any] | None = None,
        independent_review_snapshot: Mapping[str, Any] | None = None,
        generated_at: float | None = None,
    ) -> dict[str, Any]:
        """Build a read-only assurance dashboard from this session and supplied attestations."""
        self._get(session_id)
        approval_snapshot = approval_registry_snapshot
        if approval_snapshot is None and self.approval_registry is not None:
            approval_snapshot = self.approval_registry.snapshot()
        return build_research_assurance_dashboard(
            orchestrator_snapshot=self.snapshot(session_id),
            cycle_assurance=dict(cycle_assurance) if cycle_assurance is not None else None,
            approval_registry_snapshot=(
                dict(approval_snapshot) if approval_snapshot is not None else None
            ),
            independent_review_snapshot=(
                dict(independent_review_snapshot)
                if independent_review_snapshot is not None else None
            ),
            generated_at=generated_at,
        )

    def snapshot(self, session_id: str) -> dict[str, Any]:
        session = self._get(session_id)
        return {
            "schema": SCHEMA, "session_id": session.session_id, "state": session.state,
            "seed_questions": list(session.seed_questions),
            "recovery_required": session.recovery_required,
            "recovery_details": _json_copy(session.recovery_details),
            "processed_questions": list(session.processed_questions),
            "queued_questions": _json_copy(session.queue),
            "results": _json_copy(session.results), "spent": session.spent,
            "remaining": session.remaining, "question_limit": session.question_limit,
            "scheduler": session.scheduler.snapshot() if session.scheduler else None,
            "reserved_cost": session.scheduler.reserved_cost if session.scheduler else 0.0,
            "research_learning": self.learning_ledger.report(session_id),
            "durable_state": (
                self.state_store.snapshot(session_id) if self.state_store is not None else None
            ),
            "event_summary": self._event_summary(session),
            "result_record_counts": self._result_record_counts(session),
            "event_count": len(session.events), "audit_valid": self.audit_is_valid(session_id),
            "research_discovery_claimed": False, "knowledge_promoted": False,
        }

    def audit_is_valid(self, session_id: str) -> bool:
        previous = "0" * 64
        for index, event in enumerate(self._get(session_id).events):
            payload = {key: value for key, value in event.items() if key != "event_digest"}
            if event.get("sequence") != index or event.get("previous_digest") != previous:
                return False
            if event.get("event_digest") != _canonical_digest(payload):
                return False
            previous = event["event_digest"]
        return True

    @staticmethod
    def _event_summary(session: ResearchSession) -> dict[str, Any]:
        event_types: dict[str, int] = {}
        executed: dict[str, int] = {}
        blocked: dict[str, int] = {}
        failed: dict[str, int] = {}
        for event in session.events:
            event_type = event.get("event_type", "UNKNOWN")
            event_types[event_type] = event_types.get(event_type, 0) + 1
            payload = event.get("payload", {})
            if not isinstance(payload, dict):
                continue
            action = payload.get("action")
            if event_type == "ACTION_EXECUTED" and isinstance(action, str):
                executed[action] = executed.get(action, 0) + 1
            elif event_type == "ACTION_BLOCKED":
                decision = payload.get("decision", "UNKNOWN")
                key = str(decision)
                blocked[key] = blocked.get(key, 0) + 1
            elif event_type in {"ADAPTER_FAILED", "TOOL_ADAPTER_FAILED", "INVALID_COST_ESTIMATE"}:
                key = str(payload.get("status", event_type))
                failed[key] = failed.get(key, 0) + 1
        return {
            "event_type_counts": dict(sorted(event_types.items())),
            "executed_action_counts": dict(sorted(executed.items())),
            "blocked_action_decision_counts": dict(sorted(blocked.items())),
            "failed_action_counts": dict(sorted(failed.items())),
        }

    @staticmethod
    def _result_record_counts(session: ResearchSession) -> dict[str, int]:
        counts: dict[str, int] = {}
        for record in session.results:
            record_type = str(record.get("record_type", "UNKNOWN"))
            counts[record_type] = counts.get(record_type, 0) + 1
        return dict(sorted(counts.items()))

    def _record(
        self, session: ResearchSession, event_type: str, payload: dict[str, Any],
    ) -> None:
        stable_payload = _json_copy(payload)
        previous = session.events[-1]["event_digest"] if session.events else "0" * 64
        event = {
            "sequence": len(session.events), "event_type": event_type,
            "payload": stable_payload, "previous_digest": previous,
        }
        event["event_digest"] = _canonical_digest(event)
        if self.state_store is not None:
            self.state_store.append_event(session.session_id, event)
        session.events.append(event)

    def _get(self, session_id: str) -> ResearchSession:
        try:
            return self.sessions[session_id]
        except KeyError as exc:
            raise KeyError("unknown research session") from exc
