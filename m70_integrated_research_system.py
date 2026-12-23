"""M70: integrated, evidence-governed research system.

M70 wires M68 question generation, M64 hypothesis comparison, M65/M66
experiment selection, M67 cross-domain transfer, and M69 cycle control.
External execution and evidence review remain explicit injected interfaces.
No result is promoted to a claim unless a TECT assurance record passes the
local fail-closed contract and an explicit transition callback is supplied.
"""
from __future__ import annotations

from dataclasses import asdict
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Callable, Mapping

from m64_hypothesis_evolution import (
    Evidence, Hypothesis, HypothesisEvolutionEngine,
)
from m65_experiment_design import Experiment, ExperimentDesignEngine
from m66_adaptive_research import AdaptiveResearchEngine
from m67_cross_disciplinary_transfer import (
    CrossDisciplinaryTransferEngine, Finding, TargetObservation, TransferCandidate,
)
from m68_research_question_generation import ResearchQuestionGenerator
from m69_open_ended_research_loop import (
    LoopPolicy, OpenEndedResearchLoop,
)
from m59_evidence_provenance_graph import EvidenceProvenanceGraph


class IntegrationError(ValueError):
    """Invalid integration input or assurance decision."""


class IntegratedResearchSystem:
    """Connect the M64-M69 engines behind one persistent M69 campaign.

    Context contracts:
      unresolved_items: M68 gap dictionaries
      hypothesis_inputs: {evolution_id, hypotheses, evidence, error_tolerance,
                          minimum_evidence?}
      experiment_design_inputs: {design_id, priors, experiments, budget,
                                 cost_weight?, risk_weight?}
      adaptive_session_id: optional preconfigured M66 session
      transfer_findings / transfer_requests: optional M67 records
      execution_request: JSON data passed to execution_runner

    The execution runner returns {result, execution_units}; the review runner
    returns {evidence_status, tect_assurance, ...}. These two external boundaries
    are deliberately not fabricated by this integration layer.
    """

    def __init__(
        self,
        database_path: str | Path,
        *,
        execution_runner: Callable[[dict[str, Any]], Mapping[str, Any]],
        review_runner: Callable[[dict[str, Any]], Mapping[str, Any]],
        claim_transition: Callable[[Mapping[str, Any]], Mapping[str, Any]] | None = None,
    ) -> None:
        self.database_path = str(database_path)
        self.execution_runner = execution_runner
        self.review_runner = review_runner
        self.claim_transition = claim_transition

        self.questions = ResearchQuestionGenerator(self.database_path)
        self.hypotheses = HypothesisEvolutionEngine(self.database_path)
        self.experiments = ExperimentDesignEngine(self.database_path)
        self.adaptive = AdaptiveResearchEngine(self.database_path)
        self.transfers = CrossDisciplinaryTransferEngine(self.database_path)
        self.loop = OpenEndedResearchLoop(self.database_path)
        self.provenance = EvidenceProvenanceGraph(self.database_path)

        with sqlite3.connect(self.database_path) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS m70_campaigns (
                    campaign_id TEXT PRIMARY KEY,
                    last_provenance_node TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS m70_assurance_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    campaign_id TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
            """)

    def create_campaign(
        self, campaign_id: str, initial_context: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not isinstance(campaign_id, str) or not campaign_id.strip():
            raise IntegrationError("campaign_id must be non-empty")
        campaign = self.loop.create(campaign_id, initial_context)
        self.provenance.add_node(
            campaign_id, "SESSION", metadata={"milestone": "M70"},
        )
        with sqlite3.connect(self.database_path) as db:
            db.execute(
                "INSERT INTO m70_campaigns VALUES(?,?,datetime('now'))",
                (campaign_id, None),
            )
        return campaign

    def run(
        self, campaign_id: str, policy: LoopPolicy = LoopPolicy(),
    ) -> dict[str, Any]:
        if not callable(self.execution_runner) or not callable(self.review_runner):
            raise IntegrationError("execution_runner and review_runner must be callable")

        cycle_number = 0

        def runner(stage: str, context: dict[str, Any]) -> dict[str, Any]:
            nonlocal cycle_number
            if stage == "QUESTION":
                cycle_number += 1
            stage_context = dict(context)
            stage_context["_m70_cycle"] = max(1, cycle_number)
            if stage == "QUESTION":
                output = self._questions(campaign_id, stage_context)
                units = 0
            elif stage == "HYPOTHESIS":
                output = self._hypotheses(stage_context)
                units = 0
            elif stage == "EXPERIMENT_DESIGN":
                output = self._experiment_design(stage_context)
                units = 0
            elif stage == "EXECUTION":
                external = self.execution_runner(stage_context)
                if not isinstance(external, Mapping):
                    raise IntegrationError("execution_runner must return a mapping")
                units = external.get("execution_units")
                if isinstance(units, bool) or not isinstance(units, int) or units < 0:
                    raise IntegrationError("execution_runner must declare non-negative integer execution_units")
                output = {
                    "execution": external.get("result", {}),
                    "transfers": self._transfers(campaign_id, stage_context),
                }
            elif stage == "EVIDENCE_REVIEW":
                output, units = self._review(campaign_id, stage_context), 0
            else:
                raise IntegrationError(f"unsupported M69 stage: {stage}")

            self._record_provenance(campaign_id, stage, output)
            return {
                "result": output,
                "execution_units": units,
                **({"evidence_status": output["effective_evidence_status"]}
                   if stage == "EVIDENCE_REVIEW" else {}),
            }

        return self.loop.run(campaign_id, runner, policy)

    def _questions(self, campaign_id: str, context: dict[str, Any]) -> dict[str, Any]:
        items = context.get("unresolved_items", [])
        if not isinstance(items, list):
            raise IntegrationError("unresolved_items must be a list")
        cycle_id = "{}:cycle:{}".format(campaign_id, context.get("_m70_cycle", 1))
        generated = self.questions.generate(
            cycle_id, items, weights=context.get("question_weights"),
        ) if items else []
        return {
            "generated": generated,
            "count": len(generated),
            "selected_question": generated[0] if generated else None,
            "source": "M68",
        }

    def _hypotheses(self, context: dict[str, Any]) -> dict[str, Any]:
        spec = context.get("hypothesis_inputs")
        if spec is None:
            return {"status": "NOT_CONFIGURED", "source": "M64"}
        hypotheses = [Hypothesis(**item) for item in spec["hypotheses"]]
        evidence = [Evidence(**item) for item in spec.get("evidence", [])]
        cycle_id = "{}:cycle:{}".format(spec["evolution_id"], context.get("_m70_cycle", 1))
        result = self.hypotheses.compare(
            cycle_id, hypotheses, evidence,
            error_tolerance=float(spec["error_tolerance"]),
            minimum_evidence=int(spec.get("minimum_evidence", 1)),
        )
        return {"status": "ASSESSED", "source": "M64", "result": asdict(result)}

    def _experiment_design(self, context: dict[str, Any]) -> dict[str, Any]:
        adaptive_id = context.get("adaptive_session_id")
        if adaptive_id:
            recommendation = self.adaptive.recommend(adaptive_id)
            return {"source": "M66", "result": recommendation}
        spec = context.get("experiment_design_inputs")
        if spec is None:
            return {"status": "NOT_CONFIGURED", "source": "M65/M66"}
        experiments = [Experiment(**item) for item in spec["experiments"]]
        cycle_id = "{}:cycle:{}".format(spec["design_id"], context.get("_m70_cycle", 1))
        result = self.experiments.design(
            cycle_id, spec["priors"], experiments,
            float(spec["budget"]),
            float(spec.get("cost_weight", 0.0)),
            float(spec.get("risk_weight", 0.0)),
            float(spec.get("minimum_information_gain", 0.0)),
        )
        return {"source": "M65", "result": result}

    def _transfers(self, campaign_id: str, context: dict[str, Any]) -> list[dict[str, Any]]:
        results = []
        cycle = context.get("_m70_cycle", 1)
        finding_ids = {}
        for item in context.get("transfer_findings", []):
            cycle_finding_id = "{}:cycle:{}".format(item["finding_id"], cycle)
            finding_ids[item["finding_id"]] = cycle_finding_id
            finding = Finding(
                finding_id=cycle_finding_id, domain=item["domain"],
                pattern_id=item["pattern_id"], features=item["features"],
                mechanism=item["mechanism"],
                boundary_conditions=tuple(item.get("boundary_conditions", [])),
                evidence_status=item["evidence_status"],
                provenance_ids=tuple(item.get("provenance_ids", [])),
            )
            results.append({
                "type": "FINDING_REGISTERED",
                "result": self.transfers.register_finding(finding),
            })
        for item in context.get("transfer_requests", []):
            candidate = TransferCandidate(
                candidate_id="{}:cycle:{}".format(item["candidate_id"], cycle),
                source_finding_id=finding_ids.get(item["source_finding_id"], item["source_finding_id"]),
                target_domain=item["target_domain"],
                feature_mapping=item["feature_mapping"],
                hypothesis_statement=item["hypothesis_statement"],
                predictions=item["predictions"],
                target_conditions=tuple(item["target_conditions"]),
                incompatibilities=tuple(item.get("incompatibilities", [])),
            )
            proposed = self.transfers.propose(
                candidate, item["receiving_features"],
                float(item.get("minimum_similarity", 0.0)),
            )
            record = {"type": "TRANSFER_PROPOSED", "result": proposed}
            if "observations" in item:
                observations = [TargetObservation(**obs) for obs in item["observations"]]
                record["assessment"] = self.transfers.validate(
                    candidate.candidate_id, observations,
                    float(item["absolute_error_tolerance"]),
                    int(item.get("minimum_observations", 2)),
                )
            results.append(record)
        return results

    def _review(self, campaign_id: str, context: dict[str, Any]) -> dict[str, Any]:
        review = self.review_runner(dict(context))
        if not isinstance(review, Mapping):
            raise IntegrationError("review_runner must return a mapping")
        requested_status = review.get("evidence_status")
        valid_statuses = {
            "SUPPORTED_IN_TESTED_CONDITIONS", "CONTRADICTED_IN_TESTED_CONDITIONS",
            "INCONCLUSIVE", "UNVERIFIED", "INSUFFICIENT_EVIDENCE",
        }
        if requested_status not in valid_statuses:
            raise IntegrationError("review_runner returned an invalid evidence_status")

        assurance = review.get("tect_assurance", {})
        authorized = self._tect_authorized(assurance)
        effective = requested_status if authorized else "UNVERIFIED"
        transition_result = None
        transition = review.get("claim_transition")
        if transition is not None:
            if not authorized:
                transition_result = {"status": "BLOCKED", "reason": "TECT assurance gate not satisfied"}
            elif self.claim_transition is None:
                transition_result = {"status": "NOT_EXECUTED", "reason": "no claim_transition callback configured"}
            else:
                transition_result = dict(self.claim_transition(transition))
        event = {
            "requested_evidence_status": requested_status,
            "effective_evidence_status": effective,
            "tect_authorized": authorized,
            "tect_assurance": dict(assurance) if isinstance(assurance, Mapping) else {},
            "claim_transition": transition_result,
            "limitations": [
                "TECT authorization is only as trustworthy as the supplied review record and callback.",
                "This adapter does not authenticate reviewers, signatures, or evidence sources.",
                "A supported status is limited to the tested conditions and is not universal proof.",
            ],
        }
        with sqlite3.connect(self.database_path) as db:
            db.execute(
                "INSERT INTO m70_assurance_events(campaign_id,decision,payload) VALUES(?,?,?)",
                (campaign_id, "AUTHORIZED" if authorized else "BLOCKED",
                 json.dumps(event, sort_keys=True, allow_nan=False)),
            )
        return event

    @staticmethod
    def _tect_authorized(assurance: Any) -> bool:
        if not isinstance(assurance, Mapping):
            return False
        required_refs = assurance.get("evidence_refs")
        return (
            assurance.get("decision") == "AUTHORIZED"
            and isinstance(assurance.get("review_id"), str)
            and bool(assurance["review_id"].strip())
            and isinstance(required_refs, list)
            and bool(required_refs)
            and all(isinstance(ref, str) and ref.strip() for ref in required_refs)
            and assurance.get("independent_review") is True
            and assurance.get("counterexamples_considered") is True
            and isinstance(assurance.get("scope"), str)
            and bool(assurance["scope"].strip())
        )

    def _record_provenance(self, campaign_id: str, stage: str, output: Any) -> None:
        node_id = f"m70-{uuid.uuid4().hex}"
        kind = {
            "QUESTION": "ARTIFACT",
            "HYPOTHESIS": "HYPOTHESIS",
            "EXPERIMENT_DESIGN": "EXPERIMENT",
            "EXECUTION": "ARTIFACT",
            "EVIDENCE_REVIEW": "REVIEW",
        }[stage]
        self.provenance.add_node(
            node_id, kind, session_id=campaign_id,
            metadata={"milestone": "M70", "stage": stage, "output": output},
        )
        self.provenance.add_edge(campaign_id, node_id, "IN_SESSION")
        with sqlite3.connect(self.database_path) as db:
            row = db.execute(
                "SELECT last_provenance_node FROM m70_campaigns WHERE campaign_id=?",
                (campaign_id,),
            ).fetchone()
            previous = row[0] if row else None
            if previous:
                self.provenance.add_edge(previous, node_id, "DERIVED_FROM")
            db.execute(
                "UPDATE m70_campaigns SET last_provenance_node=? WHERE campaign_id=?",
                (node_id, campaign_id),
            )

    def history(self, campaign_id: str) -> list[dict[str, Any]]:
        return self.loop.history(campaign_id)

    def assurance_history(self, campaign_id: str) -> list[dict[str, Any]]:
        with sqlite3.connect(self.database_path) as db:
            rows = db.execute(
                "SELECT sequence,decision,payload FROM m70_assurance_events "
                "WHERE campaign_id=? ORDER BY sequence", (campaign_id,),
            ).fetchall()
        return [
            {"sequence": seq, "decision": decision, "payload": json.loads(payload)}
            for seq, decision, payload in rows
        ]

    def close(self) -> None:
        for engine in (
            self.questions, self.hypotheses, self.experiments, self.adaptive,
            self.transfers, self.loop, self.provenance,
        ):
            close = getattr(engine, "close", None)
            if callable(close):
                close()
