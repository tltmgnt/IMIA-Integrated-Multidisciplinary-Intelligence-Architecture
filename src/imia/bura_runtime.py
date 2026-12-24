"""BURA-Ω integration with IMIA's policy-governed research orchestrator.

This adapter runs a finite frontier batch through the existing open-ended
orchestrator. Follow-up questions returned by real adapters are retained as new
frontier candidates. No execution result is promoted to scientific knowledge.
"""
from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json
import math
from typing import Any

from imia.bura import (
    BURAPlan, ResearchFrontierItem, add_frontier_item, assess_frontier,
)
from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator

SCHEMA = "imia.bura-runtime.v1"


def _stable_id(session_id: str, parent_id: str, question: str) -> str:
    raw = json.dumps(
        [session_id, parent_id, question],
        ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8")
    return "bura-" + sha256(raw).hexdigest()[:20]


class BURAResearchRuntime:
    """Execute one bounded cycle over an open-ended, expandable research frontier.

    The injected orchestrator supplies actual research adapters. Runtime limits are
    clamped to the BURA plan; the existing policy still governs action costs and
    approvals. A processed question is marked INCONCLUSIVE pending independent
    result review, never COMPLETED/validated merely because a session ran.
    """

    def __init__(
        self,
        plan: BURAPlan,
        orchestrator: OpenEndedResearchOrchestrator,
        *,
        follow_up_estimated_cost: float = 1.0,
    ) -> None:
        errors = plan.validate()
        if errors:
            raise ValueError("; ".join(errors))
        if not isinstance(orchestrator, OpenEndedResearchOrchestrator):
            raise TypeError("orchestrator must be an OpenEndedResearchOrchestrator")
        if (isinstance(follow_up_estimated_cost, bool)
                or not isinstance(follow_up_estimated_cost, (int, float))
                or follow_up_estimated_cost < 0
                or not math.isfinite(follow_up_estimated_cost)):
            raise ValueError("follow_up_estimated_cost must be finite and non-negative")
        self.plan = plan
        self.orchestrator = orchestrator
        self.follow_up_estimated_cost = float(follow_up_estimated_cost)

    def run_cycle(
        self,
        session_id: str,
        *,
        approvals: set[str] | None = None,
    ) -> dict[str, Any]:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id is required")
        frontier = assess_frontier(self.plan)
        if frontier["decision"] != "READY":
            return {
                "schema": SCHEMA, "decision": frontier["decision"],
                "frontier_assessment": frontier, "plan": self.plan.to_dict(),
                "execution_started": False,
                "knowledge_promoted": False,
                "scientific_truth_established": False,
            }

        selected = frontier["selected"]
        selected_ids = {item["item_id"] for item in selected}
        questions = [item["question"] for item in selected]
        if len(questions) != len(set(questions)):
            raise ValueError("selected frontier questions must be unique within a cycle")
        if session_id in self.orchestrator.sessions:
            raise ValueError("session_id already exists in the injected orchestrator")

        # Instantiate a cycle-local orchestrator so the BURA limits cannot be
        # exceeded by the longer-lived orchestrator's configured budget/queue cap.
        frontier_reserved_cost = sum(float(item["estimated_cost"]) for item in selected)
        execution_budget = min(
            max(0.0, float(self.plan.cycle_budget) - frontier_reserved_cost),
            float(self.orchestrator.total_budget),
        )
        cycle_limit = min(self.plan.cycle_limit, len(selected),
                          self.orchestrator.max_questions)
        cycle_orchestrator = OpenEndedResearchOrchestrator(
            adapters=self.orchestrator.adapters,
            policy=self.orchestrator.policy,
            total_budget=execution_budget,
            max_questions=max(1, cycle_limit),
        )
        cycle_orchestrator.create_session(session_id, questions)
        result = cycle_orchestrator.run(
            session_id, max_cycles=max(1, cycle_limit), approvals=approvals,
        )

        processed = set(result.get("processed_questions", []))
        revised_frontier = []
        id_by_question = {item["question"]: item["item_id"] for item in selected}
        for raw in self.plan.frontier:
            if raw.item_id in selected_ids and raw.question in processed:
                revised_frontier.append(replace(raw, status="INCONCLUSIVE"))
            elif raw.item_id in selected_ids:
                revised_frontier.append(replace(raw, status="QUEUED"))
            else:
                revised_frontier.append(raw)
        revised_plan = replace(self.plan, frontier=tuple(revised_frontier))

        added_followups: list[str] = []
        for queued in result.get("queued_questions", []):
            if not isinstance(queued, dict):
                continue
            question = queued.get("question")
            parent_question = queued.get("parent_question")
            if not isinstance(question, str) or not question.strip():
                continue
            parent_id = id_by_question.get(parent_question)
            if parent_id is None:
                continue
            item_id = _stable_id(session_id, parent_id, question.strip())
            if any(item.item_id == item_id or item.question == question.strip()
                   for item in revised_plan.frontier):
                continue
            followup = ResearchFrontierItem(
                item_id=item_id,
                question=question.strip(),
                scope="OPEN_ENDED_FOLLOW_UP",
                relation_to_seed="DERIVED_FROM_RESEARCH_OUTPUT",
                rationale=(
                    "Candidate follow-up returned by an injected research adapter; "
                    "requires review and does not represent a finding."
                ),
                estimated_cost=self.follow_up_estimated_cost,
                status="PROPOSED",
                parent_item_id=parent_id,
            )
            revised_plan = add_frontier_item(revised_plan, followup)
            added_followups.append(item_id)

        self.plan = revised_plan
        return {
            "schema": SCHEMA,
            "decision": "CYCLE_FINISHED",
            "foundation_id": self.plan.foundation.foundation_id,
            "foundation_fingerprint": self.plan.foundation.fingerprint(),
            "selected_frontier_ids": sorted(selected_ids),
            "processed_question_count": len(processed),
            "frontier_reserved_cost": frontier_reserved_cost,
            "orchestrator_execution_budget": execution_budget,
            "combined_cycle_budget_ceiling": (
                frontier_reserved_cost + execution_budget
            ),
            "session": result,
            "new_frontier_item_ids": added_followups,
            "plan": self.plan.to_dict(),
            "next_cycle_available": any(
                item.status == "PROPOSED" for item in self.plan.frontier
            ),
            "knowledge_promoted": False,
            "scientific_truth_established": False,
            "infinite_computation": False,
        }
