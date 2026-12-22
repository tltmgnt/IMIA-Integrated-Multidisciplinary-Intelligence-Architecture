"""Causal and statistical analysis for preregistered binary-treatment studies.

Implements a transparent stratified standardization estimator for numeric
outcomes. Causal interpretation is conditional on design and assumptions
declared by the researcher; a DAG is structurally checked, not scientifically
validated.
"""
import hashlib
import json
import math
import sqlite3
import uuid
from collections import defaultdict
from datetime import datetime, timezone


class CausalAnalysisError(ValueError):
    """Invalid causal graph, analysis plan, or study data."""


def _json(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise CausalAnalysisError("inputs must be finite JSON-compatible values")


def _number(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise CausalAnalysisError(field + " must be a finite number")
    return float(value)


class CausalStatisticalAnalyzer:
    GENESIS = "0" * 64

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS causal_analysis_reports(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS causal_reports_no_update
        BEFORE UPDATE ON causal_analysis_reports BEGIN SELECT RAISE(ABORT,'append-only'); END;
        CREATE TRIGGER IF NOT EXISTS causal_reports_no_delete
        BEFORE DELETE ON causal_analysis_reports BEGIN SELECT RAISE(ABORT,'append-only'); END;
        """)
        self.db.commit()

    @staticmethod
    def validate_dag(nodes, edges):
        if not isinstance(nodes, list) or not nodes or len(nodes) != len(set(nodes)):
            raise CausalAnalysisError("DAG nodes must be a non-empty unique list")
        if any(not isinstance(n, str) or not n.strip() for n in nodes):
            raise CausalAnalysisError("DAG node names must be non-empty strings")
        if not isinstance(edges, list):
            raise CausalAnalysisError("DAG edges must be a list")
        adjacency = {n: [] for n in nodes}
        indegree = {n: 0 for n in nodes}
        seen = set()
        for edge in edges:
            if not isinstance(edge, (list, tuple)) or len(edge) != 2:
                raise CausalAnalysisError("each DAG edge must be [source, target]")
            source, target = edge
            if source not in adjacency or target not in adjacency or source == target:
                raise CausalAnalysisError("DAG edge references an invalid node")
            if (source, target) in seen:
                raise CausalAnalysisError("duplicate DAG edge")
            seen.add((source, target))
            adjacency[source].append(target)
            indegree[target] += 1
        queue = [n for n in nodes if indegree[n] == 0]
        visited = 0
        while queue:
            node = queue.pop()
            visited += 1
            for child in adjacency[node]:
                indegree[child] -= 1
                if indegree[child] == 0:
                    queue.append(child)
        if visited != len(nodes):
            raise CausalAnalysisError("causal graph contains a directed cycle")
        return {"valid": True, "node_count": len(nodes), "edge_count": len(edges)}

    def analyze(self, *, study_id, treatment, outcome, covariates,
                dag_nodes, dag_edges, backdoor_adjusters, rows,
                preregistered_plan, max_unmeasured_bias=0.0,
                now=None):
        for value, field in ((study_id, "study_id"), (treatment, "treatment"), (outcome, "outcome")):
            if not isinstance(value, str) or not value.strip():
                raise CausalAnalysisError(field + " must be non-empty text")
        if not isinstance(covariates, list) or len(covariates) != len(set(covariates)):
            raise CausalAnalysisError("covariates must be a unique list")
        if any(not isinstance(x, str) or not x.strip() for x in covariates):
            raise CausalAnalysisError("covariate names must be non-empty strings")
        if not isinstance(backdoor_adjusters, list) or len(backdoor_adjusters) != len(set(backdoor_adjusters)):
            raise CausalAnalysisError("backdoor_adjusters must be a unique list")
        if not set(backdoor_adjusters).issubset(covariates):
            raise CausalAnalysisError("adjusters must be included in measured covariates")
        graph = self.validate_dag(dag_nodes, dag_edges)
        if treatment not in dag_nodes or outcome not in dag_nodes:
            raise CausalAnalysisError("DAG must contain treatment and outcome nodes")
        for adjuster in backdoor_adjusters:
            if adjuster not in dag_nodes:
                raise CausalAnalysisError("each adjustment variable must appear in DAG")
            if [outcome, adjuster] in dag_edges or (outcome, adjuster) in dag_edges:
                raise CausalAnalysisError("outcome descendants cannot be declared as pre-treatment adjusters")
        if not isinstance(preregistered_plan, dict) or not preregistered_plan:
            raise CausalAnalysisError("a preregistered analysis plan is required")
        if not isinstance(rows, list) or not rows:
            raise CausalAnalysisError("study rows are required")
        bias = _number(max_unmeasured_bias, "max_unmeasured_bias")
        if bias < 0:
            raise CausalAnalysisError("max_unmeasured_bias must be non-negative")

        strata = defaultdict(lambda: {0: [], 1: []})
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                raise CausalAnalysisError("each observation must be an object")
            required = {treatment, outcome, *covariates}
            if not required.issubset(row):
                raise CausalAnalysisError("observation is missing required fields")
            t = row[treatment]
            if isinstance(t, bool):
                t = int(t)
            if t not in (0, 1):
                raise CausalAnalysisError("treatment must be binary 0/1")
            y = _number(row[outcome], "outcome")
            key = tuple(_json(row[c]) for c in backdoor_adjusters)
            strata[key][t].append(y)

        n = len(rows)
        arm_counts = {str(arm): sum(len(group[arm]) for group in strata.values()) for arm in (0,1)}
        if not arm_counts["0"] or not arm_counts["1"]:
            raise CausalAnalysisError("both treatment arms must be represented")
        missing_overlap = [str(k) for k,v in strata.items() if not v[0] or not v[1]]
        if missing_overlap:
            raise CausalAnalysisError("positivity/overlap failure: every adjustment stratum needs both treatment arms")

        estimate = 0.0
        variance = 0.0
        stratum_details = []
        for key in sorted(strata):
            control, treated = strata[key][0], strata[key][1]
            weight = (len(control) + len(treated)) / n
            mean0 = sum(control) / len(control)
            mean1 = sum(treated) / len(treated)
            diff = mean1 - mean0
            var0 = (sum((x-mean0)**2 for x in control)/(len(control)-1)) if len(control)>1 else 0.0
            var1 = (sum((x-mean1)**2 for x in treated)/(len(treated)-1)) if len(treated)>1 else 0.0
            estimate += weight * diff
            variance += weight**2 * (var0/len(control) + var1/len(treated))
            stratum_details.append({"stratum": list(key), "population_weight": weight,
                "control_n":len(control), "treated_n":len(treated),
                "control_mean":mean0, "treated_mean":mean1, "difference":diff})
        se = math.sqrt(max(0.0, variance))
        ci = [estimate - 1.96*se, estimate + 1.96*se]
        sensitivity = {"assumed_max_absolute_unmeasured_bias": bias,
            "bias_adjusted_effect_range": [estimate-bias, estimate+bias],
            "bias_adjusted_ci_envelope": [ci[0]-bias, ci[1]+bias]}
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise CausalAnalysisError("now must be timezone-aware")
        report = {
            "schema":"imia.causal-statistical-analysis/1.0", "report_id":str(uuid.uuid4()),
            "study_id":study_id, "treatment":treatment, "outcome":outcome,
            "covariates":covariates, "backdoor_adjusters":backdoor_adjusters,
            "dag_validation":graph, "dag_nodes":dag_nodes, "dag_edges":dag_edges,
            "preregistered_plan":preregistered_plan,
            "preregistered_plan_digest":hashlib.sha256(_json(preregistered_plan).encode()).hexdigest(),
            "sample_size":n, "arm_counts":arm_counts,
            "estimator":"STRATIFIED_STANDARDIZATION_BINARY_TREATMENT_CONTINUOUS_OUTCOME",
            "adjusted_average_treatment_effect":estimate,
            "standard_error":se, "confidence_interval_95_normal_approximation":ci,
            "strata":stratum_details, "unmeasured_confounding_sensitivity":sensitivity,
            "interpretation":"ASSOCIATIONAL_UNLESS_DESIGN_AND_IDENTIFICATION_ASSUMPTIONS_JUSTIFIED",
            "causal_identification_assumptions":[
                "Consistency and well-defined treatment are assumed, not tested.",
                "Conditional exchangeability given declared adjusters is assumed, not established by DAG syntax.",
                "Positivity is checked only for observed adjustment strata.",
                "No interference between units is assumed unless modeled separately.",
                "The supplied DAG and adjustment set require domain-expert review."
            ],
            "limitations":[
                "The estimator is limited to binary treatment and numeric outcomes.",
                "The normal-approximation interval is not robust to all small-sample or clustered designs.",
                "Sparse strata and within-stratum dependence may invalidate uncertainty estimates.",
                "The sensitivity interval addresses only a caller-declared additive bias bound.",
                "Acyclic graph validation does not prove graph correctness or causal identification.",
                "No claim state changes and no scientific truth determination occur."
            ],
            "claim_state_changed":False, "scientific_resolution_established":False,
            "created_at":timestamp.astimezone(timezone.utc).isoformat()
        }
        _json(report)
        previous_row=self.db.execute("SELECT record_hash FROM causal_analysis_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous=previous_row[0] if previous_row else self.GENESIS
        record={"report":report,"previous_hash":previous}
        record_hash=hashlib.sha256(_json(record).encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT INTO causal_analysis_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                (report["report_id"],_json(report),previous,record_hash,report["created_at"]))
        return {**report,"previous_hash":previous,"record_hash":record_hash}

    def verify_ledger(self):
        previous=self.GENESIS; checked=0
        for raw,prev,stored in self.db.execute("SELECT report_json,previous_hash,record_hash FROM causal_analysis_reports ORDER BY seq"):
            actual=hashlib.sha256(_json({"report":json.loads(raw),"previous_hash":prev}).encode()).hexdigest()
            if prev!=previous or actual!=stored:
                return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous=stored; checked+=1
        return {"valid":True,"records_checked":checked,"head_hash":previous}

    def close(self):
        self.db.close()
