"""Auditable causal-model screening and mechanism-hypothesis planning for IMIA.

This module validates user-specified causal DAG candidates, records assumptions,
screens common-cause structures, compares externally supplied model diagnostics,
and emits test plans. It does not discover causality from correlations or claim
causal identification without explicit assumptions and evidence review.
"""
import hashlib
import json
import sqlite3
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone


class CausalDiscoveryError(ValueError):
    """Invalid causal discovery input."""


GENESIS = "0" * 64
CAUSAL_STATES = {"PROPOSED", "UNVERIFIED", "UNDER_REVIEW", "SUPPORTED", "REJECTED"}
EDGE_KINDS = {"ASSOCIATION", "CAUSAL_CANDIDATE", "MECHANISTIC_CANDIDATE"}
ASSUMPTION_TYPES = {
    "TEMPORAL_ORDER", "NO_UNMEASURED_CONFOUNDING", "CONSISTENCY",
    "POSITIVITY", "NO_INTERFERENCE", "MEASUREMENT_VALIDITY",
    "MODEL_SPECIFICATION", "SELECTION_BIAS_ASSESSED",
}


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise CausalDiscoveryError("input must be finite JSON-compatible data")


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _required_text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise CausalDiscoveryError(name + " must be non-empty text")
    return value.strip()


def _ancestors(node, parents):
    found, queue = set(), list(parents.get(node, ()))
    while queue:
        current = queue.pop()
        if current not in found:
            found.add(current)
            queue.extend(parents.get(current, ()))
    return found


def _descendants(node, children):
    found, queue = set(), list(children.get(node, ()))
    while queue:
        current = queue.pop()
        if current not in found:
            found.add(current)
            queue.extend(children.get(current, ()))
    return found


def _has_path(start, end, children):
    return end in _descendants(start, children)


class CausalDiscoveryEngine:
    """Build reviewable causal-model candidates and mechanism test plans."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS causal_discovery_reports (
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TRIGGER IF NOT EXISTS causal_reports_no_update
        BEFORE UPDATE ON causal_discovery_reports
        BEGIN SELECT RAISE(ABORT, 'append-only causal report ledger'); END;
        CREATE TRIGGER IF NOT EXISTS causal_reports_no_delete
        BEFORE DELETE ON causal_discovery_reports
        BEGIN SELECT RAISE(ABORT, 'append-only causal report ledger'); END;
        """)
        self.db.commit()

    @staticmethod
    def validate_model(model):
        errors = []
        if not isinstance(model, dict):
            return ["model must be an object"]
        variables, edges = model.get("variables"), model.get("edges")
        if not isinstance(variables, list) or not isinstance(edges, list):
            return ["variables and edges must be lists"]
        ids = [v.get("variable_id") for v in variables if isinstance(v, dict)]
        if len(ids) != len(variables) or any(not isinstance(x, str) or not x for x in ids):
            errors.append("every variable requires a non-empty variable_id")
        if len(set(ids)) != len(ids):
            errors.append("variable identifiers must be unique")
        known = set(ids)
        parents, children = defaultdict(set), defaultdict(set)
        for edge in edges:
            if not isinstance(edge, dict):
                errors.append("each edge must be an object")
                continue
            src, dst = edge.get("source"), edge.get("target")
            if src not in known or dst not in known:
                errors.append("edge references an unknown variable")
                continue
            if src == dst:
                errors.append("self loops are not permitted in a causal DAG")
            if edge.get("kind") not in EDGE_KINDS:
                errors.append("unsupported edge kind")
            if edge.get("causal_status", "UNVERIFIED") not in CAUSAL_STATES:
                errors.append("unsupported causal status")
            if edge.get("kind") in {"CAUSAL_CANDIDATE", "MECHANISTIC_CANDIDATE"}:
                if not isinstance(edge.get("evidence_refs", []), list):
                    errors.append("evidence_refs must be a list")
            parents[dst].add(src)
            children[src].add(dst)
        # Kahn's algorithm: candidate causal structures must be acyclic.
        indegree = {node: len(parents[node]) for node in known}
        queue = deque(node for node, degree in indegree.items() if degree == 0)
        visited = 0
        while queue:
            node = queue.popleft()
            visited += 1
            for child in children[node]:
                indegree[child] -= 1
                if indegree[child] == 0:
                    queue.append(child)
        if visited != len(known):
            errors.append("causal graph contains a directed cycle")
        return errors

    @staticmethod
    def _assess_assumptions(assumptions):
        if not isinstance(assumptions, list):
            raise CausalDiscoveryError("assumptions must be a list")
        seen = set()
        assessed = []
        for item in assumptions:
            if not isinstance(item, dict):
                raise CausalDiscoveryError("each assumption must be an object")
            kind = item.get("type")
            if kind not in ASSUMPTION_TYPES:
                raise CausalDiscoveryError("unknown causal assumption type: " + str(kind))
            if kind in seen:
                raise CausalDiscoveryError("duplicate assumption type: " + kind)
            seen.add(kind)
            status = item.get("status", "UNASSESSED")
            if status not in {"UNASSESSED", "PLAUSIBLE", "CHALLENGED", "SUPPORTED_BY_REVIEW"}:
                raise CausalDiscoveryError("invalid assumption status")
            assessed.append({"type": kind, "statement": _required_text(
                item.get("statement"), "assumption.statement"),
                "status": status, "evidence_refs": item.get("evidence_refs", [])})
        return assessed

    @staticmethod
    def screen_confounders(model, exposure, outcome):
        errors = CausalDiscoveryEngine.validate_model(model)
        if errors:
            raise CausalDiscoveryError("; ".join(errors))
        ids = {v["variable_id"] for v in model["variables"]}
        if exposure not in ids or outcome not in ids:
            raise CausalDiscoveryError("exposure and outcome must be declared variables")
        parents, children = defaultdict(set), defaultdict(set)
        for edge in model["edges"]:
            # Association-only observations do not define arrow direction.
            if edge.get("kind") not in {"CAUSAL_CANDIDATE", "MECHANISTIC_CANDIDATE"}:
                continue
            parents[edge["target"]].add(edge["source"])
            children[edge["source"]].add(edge["target"])
        # Potential common ancestors are screening candidates, not adjudicated confounders.
        common = _ancestors(exposure, parents) & _ancestors(outcome, parents)
        candidates = sorted(node for node in common
                            if node not in {exposure, outcome}
                            and _has_path(node, exposure, children)
                            and _has_path(node, outcome, children))
        return {
            "exposure": exposure, "outcome": outcome,
            "potential_common_causes": candidates,
            "status": "POTENTIAL_CONFOUNDERS_REQUIRE_DOMAIN_REVIEW",
            "adjustment_set_identified": False,
            "warning": "Common-ancestor screening is not a valid adjustment-set proof; assess colliders, mediators, selection, and measurement."
        }

    @staticmethod
    def compare_models(model_candidates):
        if not isinstance(model_candidates, list) or not model_candidates:
            raise CausalDiscoveryError("at least one model candidate is required")
        rows = []
        for candidate in model_candidates:
            if not isinstance(candidate, dict):
                raise CausalDiscoveryError("model candidate must be an object")
            model_id = _required_text(candidate.get("model_id"), "model_id")
            diagnostics = candidate.get("diagnostics")
            if not isinstance(diagnostics, dict):
                raise CausalDiscoveryError("diagnostics must be supplied explicitly")
            # Do not invent a universal score. Preserve named diagnostics and their provenance.
            rows.append({"model_id": model_id,
                         "diagnostics": diagnostics,
                         "evidence_refs": candidate.get("evidence_refs", []),
                         "review_status": candidate.get("review_status", "UNREVIEWED")})
        return {"candidates": rows, "ranking": None,
                "status": "COMPARATIVE_DIAGNOSTICS_ONLY",
                "reason": "No model is ranked without a declared decision rule, comparable data, and reviewed assumptions."}

    @staticmethod
    def reconstruct_mechanism(model, exposure, outcome):
        errors = CausalDiscoveryEngine.validate_model(model)
        if errors:
            raise CausalDiscoveryError("; ".join(errors))
        ids = {v["variable_id"] for v in model["variables"]}
        if exposure not in ids or outcome not in ids:
            raise CausalDiscoveryError("exposure and outcome must be declared variables")
        children = defaultdict(list)
        for edge in model["edges"]:
            if edge.get("kind") in {"CAUSAL_CANDIDATE", "MECHANISTIC_CANDIDATE"}:
                children[edge["source"]].append(edge["target"])
        paths = []
        def walk(node, path, seen):
            if node == outcome:
                paths.append(path)
                return
            for child in sorted(children[node]):
                if child not in seen:
                    walk(child, path + [child], seen | {child})
        walk(exposure, [exposure], {exposure})
        return {
            "exposure": exposure, "outcome": outcome,
            "candidate_paths": paths,
            "mechanism_status": "PROPOSED_PATHS_REQUIRE_VALIDATION" if paths else "NO_CANDIDATE_PATH_FOUND",
            "mechanism_established": False,
            "limitations": [
                "Directed paths are supplied model hypotheses, not discovered mechanisms.",
                "Intermediate variables require temporal, biological, physical, and measurement validation.",
                "A path does not establish mediation or identify a causal effect."
            ]
        }

    @staticmethod
    def build_counterfactual_plan(exposure, outcome, intervention_value, assumptions):
        exposure = _required_text(exposure, "exposure")
        outcome = _required_text(outcome, "outcome")
        return {
            "plan_id": str(uuid.uuid4()), "exposure": exposure, "outcome": outcome,
            "intervention": {"variable": exposure, "set_to": intervention_value},
            "required_inputs": ["identified causal model", "structural equations",
                "exogenous-variable assumptions", "observed data and measurement model",
                "positivity and consistency assessment"],
            "assumptions": assumptions,
            "status": "COUNTERFACTUAL_NOT_COMPUTED",
            "estimated_effect": None,
            "warning": "This is an analysis plan only. No counterfactual outcome or treatment effect is estimated."
        }

    def analyze(self, *, campaign_id, graph_report, causal_model,
                assumptions, exposure, outcome, model_candidates=None,
                intervention_value=None, now=None):
        campaign_id = _required_text(campaign_id, "campaign_id")
        if not isinstance(graph_report, dict) or graph_report.get("schema") != "imia.scientific-knowledge-graph-integration/1.0":
            raise CausalDiscoveryError("unsupported scientific knowledge graph report")
        graph_report_id = _required_text(graph_report.get("report_id"), "graph_report.report_id")
        errors = self.validate_model(causal_model)
        if errors:
            raise CausalDiscoveryError("; ".join(errors))
        assessed = self._assess_assumptions(assumptions)
        confounders = self.screen_confounders(causal_model, exposure, outcome)
        mechanism = self.reconstruct_mechanism(causal_model, exposure, outcome)
        comparison = self.compare_models(model_candidates) if model_candidates else {
            "candidates": [], "ranking": None, "status": "NOT_PROVIDED"}
        counterfactual = self.build_counterfactual_plan(
            exposure, outcome, intervention_value, assessed) if intervention_value is not None else None
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise CausalDiscoveryError("now must be timezone-aware")
        created = timestamp.astimezone(timezone.utc).isoformat()
        model_digest = _digest(causal_model)
        report = {
            "schema": "imia.autonomous-causal-discovery/1.0",
            "report_id": str(uuid.uuid4()), "campaign_id": campaign_id,
            "created_at": created,
            "upstream": {"knowledge_graph_report_id": graph_report_id,
                         "knowledge_graph_digest": _digest(graph_report),
                         "causal_model_digest": model_digest},
            "causal_model": causal_model,
            "assumptions": assessed,
            "confounder_screen": confounders,
            "mechanism_reconstruction": mechanism,
            "model_comparison": comparison,
            "counterfactual_plan": counterfactual,
            "research_hypotheses": [{
                "hypothesis_id": "causal-hypothesis:" + model_digest[:20],
                "statement": "Evaluate whether intervention on " + exposure +
                    " changes " + outcome + " under the declared causal model.",
                "status": "UNVERIFIED_HYPOTHESIS", "falsifiable": True,
                "required_tests": ["temporal precedence", "confounding sensitivity",
                    "alternative model comparison", "independent replication"],
                "evidence_mode": "INFERRED", "causal_effect_estimated": False}],
            "governance": {
                "causal_claim_accepted": False, "mechanism_accepted": False,
                "counterfactual_effect_computed": False,
                "inferred_relationships_promoted_to_evidence": False,
                "assumptions_require_review": True, "independent_validation_required": True},
            "limitations": [
                "A DAG encodes assumptions; observational data alone do not generally identify causal effects.",
                "Potential confounders are screening candidates, not a proven adjustment set.",
                "No effect estimate, p-value, causal identification proof, or mechanistic validation is computed.",
                "Model comparison preserves supplied diagnostics and does not fabricate a universal ranking.",
                "A knowledge graph edge is not automatically a causal edge."
            ]}
        previous_row = self.db.execute(
            "SELECT record_hash FROM causal_discovery_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous = previous_row[0] if previous_row else GENESIS
        record_hash = _digest({"report": report, "previous_hash": previous})
        with self.db:
            self.db.execute(
                "INSERT INTO causal_discovery_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                (report["report_id"], _canonical(report), previous, record_hash, created))
        return {**report, "previous_hash": previous, "record_hash": record_hash}

    def verify_ledger(self):
        previous, checked = GENESIS, 0
        for raw, prev, stored in self.db.execute(
            "SELECT report_json,previous_hash,record_hash FROM causal_discovery_reports ORDER BY seq"):
            if prev != previous or _digest({"report": json.loads(raw), "previous_hash": prev}) != stored:
                return {"valid": False, "records_checked": checked, "failed_sequence": checked + 1}
            previous, checked = stored, checked + 1
        return {"valid": True, "records_checked": checked, "head_hash": previous}

    def close(self):
        self.db.close()
