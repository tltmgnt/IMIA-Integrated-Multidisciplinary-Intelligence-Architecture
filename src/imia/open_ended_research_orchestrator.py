"""Policy-governed open-ended research orchestration.

Adapters are injected and must return JSON-compatible actual outputs. Missing adapters
are reported, not simulated. Exploration remains independent of evidence promotion.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from hashlib import sha256
import json
import math
from typing import Any, Callable, Mapping

from imia.research_planner import ResearchCandidate, plan_research_actions
from imia.research_event_store import ResearchEventStore
from imia.open_research_policy import (
    EXPLORATORY_ACTIONS, OpenResearchPolicy, ResearchRequest,
    evaluate_research_request,
)

SCHEMA = "imia.open-ended-research-orchestrator.v1"
Adapter = Callable[[dict[str, Any]], Any]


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


class OpenEndedResearchOrchestrator:
    """Adaptive question/hypothesis/experiment loop behind W3.9 policy gates."""

    def __init__(
        self,
        adapters: Mapping[str, Adapter],
        policy: OpenResearchPolicy | None = None,
        total_budget: float = 100.0,
        max_questions: int = 25,
        event_store: ResearchEventStore | None = None,
    ) -> None:
        if not isinstance(adapters, Mapping):
            raise TypeError("adapters must be a mapping")
        if any(action not in EXPLORATORY_ACTIONS or not callable(adapter)
               for action, adapter in adapters.items()):
            raise ValueError("adapters must map registered exploratory actions to callables")
        if (isinstance(total_budget, bool) or not isinstance(total_budget, (int, float))
                or not math.isfinite(total_budget) or total_budget < 0):
            raise ValueError("total_budget must be a finite non-negative number")
        if isinstance(max_questions, bool) or not isinstance(max_questions, int) or max_questions < 1:
            raise ValueError("max_questions must be a positive integer")
        self.adapters = dict(adapters)
        self.policy = policy or OpenResearchPolicy(max_estimated_cost=total_budget)
        if self.policy.validate():
            raise ValueError("policy is invalid")
        self.total_budget = float(total_budget)
        self.max_questions = max_questions
        if event_store is not None and not isinstance(event_store, ResearchEventStore):
            raise TypeError("event_store must be a ResearchEventStore or None")
        self.sessions: dict[str, ResearchSession] = {}
        self.event_store = event_store
        self._research_learning_adapter: Any | None = None

    def attach_research_learning_adapter(self, adapter: Any) -> None:
        """Attach the session-bound learning adapter used for approved ranking only."""
        if getattr(adapter, "orchestrator", None) is not self or not callable(
            getattr(adapter, "priority_overrides_for_session", None)
        ):
            raise TypeError("learning adapter must be bound to this orchestrator")
        if self._research_learning_adapter not in (None, adapter):
            raise ValueError("a research learning adapter is already attached")
        self._research_learning_adapter = adapter

    @staticmethod
    def approval_id(
        session_id: str, question: str, action: str, occurrence: int = 1,
    ) -> str:
        """Stable, single-occurrence approval key; action names alone are not approvals."""
        if isinstance(occurrence, bool) or not isinstance(occurrence, int) or occurrence < 1:
            raise ValueError("occurrence must be a positive integer")
        digest = _canonical_digest(question)
        return f"{session_id}:{digest[:16]}:{occurrence}:{action}"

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
        )
        self.sessions[session_id] = session
        self._record(session, "SESSION_CREATED", {"seed_questions": normalized})
        return session

    def run(
        self, session_id: str, *, max_cycles: int = 10,
        approvals: set[str] | None = None,
    ) -> dict[str, Any]:
        session = self._get(session_id)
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
        if session.state == "LIMIT_REACHED" and len(session.processed_questions) >= session.question_limit:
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
            has_research_candidates = "research_candidates" in context
            raw_candidates = context.pop("research_candidates", None)
            max_planned_actions = context.pop("max_planned_actions", 5)
            max_planned_risk = context.pop("max_planned_risk", 0.8)
            self._record(session, "QUESTION_SELECTED", context)

            planned_actions = None
            if has_research_candidates:
                try:
                    if not isinstance(raw_candidates, list):
                        raise ValueError("research_candidates must be a list")
                    candidates = [ResearchCandidate(**item) for item in raw_candidates]
                    if any(item.question_id != question for item in candidates):
                        raise ValueError("every research candidate must target the current question")
                    candidate_actions = [item.action for item in candidates]
                    if len(candidate_actions) != len(set(candidate_actions)):
                        raise ValueError("only one candidate per optional action is supported per question")
                    optional_actions = {
                        "FORM_COMPETING_THEORIES", "DESIGN_EXPERIMENT",
                        "RUN_INTERNAL_EXPERIMENT", "INVESTIGATE_CONTRADICTION",
                        "CROSS_DOMAIN_SEARCH", "REVISE_HYPOTHESIS",
                    }
                    if any(item.action not in optional_actions for item in candidates):
                        raise ValueError(
                            "research_candidates may select optional stages only; "
                            "EXPLORE and GENERATE_HYPOTHESIS remain mandatory"
                        )
                    cost_estimates = context.get("cost_estimates", {})
                    if not isinstance(cost_estimates, Mapping):
                        raise ValueError("cost_estimates must be a mapping")
                    cost_estimates = dict(cost_estimates)
                    for candidate in candidates:
                        declared = cost_estimates.get(candidate.action)
                        if declared is not None and declared != candidate.estimated_cost:
                            raise ValueError(
                                f"planner and execution cost estimates differ for {candidate.action}"
                            )
                        cost_estimates[candidate.action] = candidate.estimated_cost
                    context["cost_estimates"] = cost_estimates
                    mandatory_cost = sum(
                        self._estimate_cost(action, context)
                        for action in ("EXPLORE", "GENERATE_HYPOTHESIS")
                    )
                    if mandatory_cost > session.remaining:
                        raise ValueError(
                            "mandatory exploration and hypothesis stages exceed remaining budget"
                        )
                    optional_budget = session.remaining - mandatory_cost
                    priority_overrides = {}
                    if self._research_learning_adapter is not None:
                        priority_overrides = (
                            self._research_learning_adapter.priority_overrides_for_session(
                                session_id
                            )
                        )
                        self._record(session, "RESEARCH_LEARNING_PRIORITY_OVERRIDES_READ", {
                            "question_digest": _canonical_digest(question),
                            "approved_priority_overrides": priority_overrides,
                        })
                    plan = plan_research_actions(
                        candidates, available_budget=optional_budget,
                        max_actions=max_planned_actions,
                        max_risk=max_planned_risk,
                        approved_priority_overrides=priority_overrides,
                    )
                    planned_actions = {entry["action"] for entry in plan["selected"]}
                    if ("RUN_INTERNAL_EXPERIMENT" in planned_actions
                            and "DESIGN_EXPERIMENT" not in planned_actions):
                        removed = [entry for entry in plan["selected"]
                                   if entry["action"] == "RUN_INTERNAL_EXPERIMENT"]
                        plan["selected"] = [entry for entry in plan["selected"]
                                            if entry["action"] != "RUN_INTERNAL_EXPERIMENT"]
                        for entry in removed:
                            plan["rejected"].append({
                                "candidate_id": entry["candidate_id"],
                                "decision": "INELIGIBLE",
                                "reasons": ["DESIGN_EXPERIMENT_DEPENDENCY_NOT_SELECTED"],
                            })
                        plan["selected_count"] = len(plan["selected"])
                        plan["total_selected_cost"] = round(sum(
                            entry["estimated_cost"] for entry in plan["selected"]
                        ), 12)
                        plan["remaining_budget"] = round(
                            plan["available_budget"] - plan["total_selected_cost"], 12
                        )
                        planned_actions.discard("RUN_INTERNAL_EXPERIMENT")
                    context["planned_approval_actions"] = [
                        entry["action"] for entry in plan["selected"]
                        if entry["requires_approval"]
                    ]
                    self._record(session, "RESEARCH_ACTION_PLAN_CREATED", {
                        "question_digest": _canonical_digest(question),
                        "plan": plan,
                    })
                except (TypeError, ValueError, KeyError) as exc:
                    self._record(session, "RESEARCH_ACTION_PLAN_REJECTED", {
                        "question_digest": _canonical_digest(question),
                        "error": f"{type(exc).__name__}: {exc}",
                    })
                    continue

            exploration = self._invoke(session, "EXPLORE", context, approved)
            if not exploration["executed"]:
                continue
            context["exploration"] = exploration["output"]
            self._enqueue_followups(session, question, exploration["output"], "EXPLORE")

            generated = self._invoke(session, "GENERATE_HYPOTHESIS", context, approved)
            if not generated["executed"]:
                continue
            context["hypotheses"] = generated["output"]
            self._enqueue_followups(session, question, generated["output"], "HYPOTHESIS")

            for action, context_key, followup_origin in (
                ("FORM_COMPETING_THEORIES", "competing_theories", "COMPETING_THEORY"),
                ("DESIGN_EXPERIMENT", "experiment_design", "EXPERIMENT_DESIGN"),
            ):
                if planned_actions is not None and action not in planned_actions:
                    continue
                stage = self._invoke(session, action, context, approved)
                if stage["executed"]:
                    context[context_key] = stage["output"]
                    self._enqueue_followups(session, question, stage["output"], followup_origin)
                    if action == "DESIGN_EXPERIMENT":
                        if planned_actions is not None and "RUN_INTERNAL_EXPERIMENT" not in planned_actions:
                            continue
                        experiment = self._invoke(
                            session, "RUN_INTERNAL_EXPERIMENT", context, approved
                        )
                        if experiment["executed"]:
                            context["experiment_result"] = experiment["output"]
                            self._retain(session, "EXPERIMENT_RESULT", question, experiment["output"])
                            self._enqueue_followups(
                                session, question, experiment["output"], "EXPERIMENT"
                            )

            for action, context_key, record_type, origin in (
                ("INVESTIGATE_CONTRADICTION", "contradiction_investigation",
                 "CONTRADICTION_INVESTIGATION", "CONTRADICTION"),
                ("CROSS_DOMAIN_SEARCH", "cross_domain_results", None, "CROSS_DOMAIN"),
                ("REVISE_HYPOTHESIS", "hypothesis_revision", "HYPOTHESIS_REVISION", "REVISION"),
            ):
                if planned_actions is not None and action not in planned_actions:
                    continue
                stage = self._invoke(session, action, context, approved)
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

    def extend_session_limit(self, session_id: str, new_limit: int) -> dict[str, Any]:
        session = self._get(session_id)
        if isinstance(new_limit, bool) or not isinstance(new_limit, int):
            raise ValueError("new_limit must be an integer")
        if new_limit <= session.question_limit:
            raise ValueError("new_limit must exceed the current question limit")
        session.question_limit = new_limit
        if session.state == "LIMIT_REACHED":
            session.state = "PAUSED"
        self._record(session, "SESSION_LIMIT_EXTENDED", {"new_limit": new_limit})
        return self.snapshot(session_id)

    def _invoke(
        self, session: ResearchSession, action: str, context: dict[str, Any],
        approvals: set[str],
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
        request = ResearchRequest(
            request_id=request_id, action=action, estimated_cost=estimated_cost,
            evidence_state=str(context.get("evidence_state", "UNVERIFIED")),
            requires_external_effect=(
                context.get("requires_external_effect", False)
                or action in context.get("planned_approval_actions", [])
            ),
            sensitive=context.get("sensitive", False),
            irreversible=context.get("irreversible", False),
            physical_world=context.get("physical_world", False),
        )
        if estimated_cost > session.remaining:
            decision = {
                "allowed": False, "decision": "SESSION_BUDGET_EXCEEDED",
                "errors": ["estimated cost exceeds remaining session budget"],
            }
        else:
            decision = evaluate_research_request(
                request, self.policy, approval_granted=request_id in approvals,
            )
        if not decision.get("allowed"):
            self._record(session, "ACTION_BLOCKED", {
                "action": action, "decision": decision["decision"],
                "request_id": request_id, "estimated_cost": estimated_cost,
            })
            return {"executed": False, "status": decision["decision"],
                    "action": action, "policy": decision, "output": None}

        try:
            output = adapter(deepcopy(context))
            output_snapshot = _json_copy(output)
            output_digest = _canonical_digest(output_snapshot)
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            self._retain(session, "FAILED_EXPERIMENT_OR_ADAPTER", context["question"], {
                "action": action, "error": error,
            })
            self._record(session, "ADAPTER_FAILED", {
                "action": action, "error_digest": _canonical_digest(error),
            })
            return {"executed": False, "status": "ADAPTER_FAILED",
                    "action": action, "error": error, "output": None}

        session.spent += estimated_cost
        session.remaining -= estimated_cost
        self._record(session, "ACTION_EXECUTED", {
            "action": action, "request_id": request_id,
            "estimated_cost": estimated_cost, "output_digest": output_digest,
        })
        return {"executed": True, "status": "EXECUTED",
                "action": action, "output": output_snapshot}

    @staticmethod
    def _estimate_cost(action: str, context: dict[str, Any]) -> float:
        estimates = context.get("cost_estimates", {})
        if not isinstance(estimates, Mapping):
            raise ValueError("cost_estimates must be a mapping")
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

    def snapshot(self, session_id: str) -> dict[str, Any]:
        session = self._get(session_id)
        return {
            "schema": SCHEMA, "session_id": session.session_id, "state": session.state,
            "processed_questions": list(session.processed_questions),
            "queued_questions": _json_copy(session.queue),
            "results": _json_copy(session.results), "spent": session.spent,
            "remaining": session.remaining, "question_limit": session.question_limit,
            "event_count": len(session.events), "audit_valid": self.audit_is_valid(session_id),
            "research_discovery_claimed": False, "knowledge_promoted": False,
        }

    def assurance_dashboard(
        self,
        session_id: str,
        *,
        cycle_assurance: dict[str, Any] | None = None,
        approval_registry_snapshot: dict[str, Any] | None = None,
        independent_review_snapshot: dict[str, Any] | None = None,
        scheduler_snapshot: dict[str, Any] | None = None,
        generated_at: float | None = None,
    ) -> dict[str, Any]:
        """Build a read-only assurance report for one session; no controls are changed."""
        from imia.research_assurance_dashboard import build_research_assurance_dashboard

        session = self._get(session_id)
        snapshot = self.snapshot(session_id)
        snapshot["events"] = _json_copy(session.events)
        learning_snapshot = None
        if self._research_learning_adapter is not None:
            learning_snapshot = self._research_learning_adapter.report(session_id)
        return build_research_assurance_dashboard(
            orchestrator_snapshot=snapshot,
            cycle_assurance=cycle_assurance,
            approval_registry_snapshot=approval_registry_snapshot,
            independent_review_snapshot=independent_review_snapshot,
            scheduler_snapshot=scheduler_snapshot,
            research_learning_snapshot=learning_snapshot,
            generated_at=generated_at,
        )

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
        # Durable commit precedes in-memory acceptance: storage failures fail closed.
        if self.event_store is not None:
            self.event_store.append_event(session.session_id, event)
        session.events.append(event)

    def _get(self, session_id: str) -> ResearchSession:
        try:
            return self.sessions[session_id]
        except KeyError as exc:
            raise KeyError("unknown research session") from exc
