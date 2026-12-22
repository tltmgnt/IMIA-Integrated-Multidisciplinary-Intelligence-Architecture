"""Evidence-aware research portfolio prioritization and budget allocation.

This is a transparent heuristic decision-support engine, not an optimizer of
scientific truth. Scores and constraints are declared by users and reviewers.
"""
import hashlib
import json
import math
import sqlite3
import uuid
from datetime import datetime, timezone


class PortfolioError(ValueError):
    """Invalid portfolio, scoring weights, dependency graph, or budget."""


DIMENSIONS = ("novelty", "impact", "information_gain", "feasibility",
              "evidence_gap", "urgency")


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise PortfolioError("inputs must be finite JSON-compatible values")


def _unit(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or not 0 <= value <= 1:
        raise PortfolioError(field + " must be a finite number between 0 and 1")
    return float(value)


class ResearchPortfolioOptimizer:
    GENESIS = "0" * 64

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS research_portfolio_reports(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS portfolio_reports_no_update
        BEFORE UPDATE ON research_portfolio_reports BEGIN SELECT RAISE(ABORT,'append-only'); END;
        CREATE TRIGGER IF NOT EXISTS portfolio_reports_no_delete
        BEFORE DELETE ON research_portfolio_reports BEGIN SELECT RAISE(ABORT,'append-only'); END;
        """)
        self.db.commit()

    @staticmethod
    def _text(value, field):
        if not isinstance(value, str) or not value.strip():
            raise PortfolioError(field + " must be non-empty text")
        return value.strip()

    @classmethod
    def _normalize(cls, projects, weights):
        if not isinstance(projects, list) or not projects:
            raise PortfolioError("projects must be a non-empty list")
        if not isinstance(weights, dict) or set(weights) != set(DIMENSIONS):
            raise PortfolioError("weights must define every scoring dimension exactly")
        normalized_weights = {k:_unit(v, "weight."+k) for k,v in weights.items()}
        if not math.isclose(sum(normalized_weights.values()), 1.0, abs_tol=1e-9):
            raise PortfolioError("scoring weights must sum to 1")
        result, ids = [], set()
        for item in projects:
            if not isinstance(item, dict):
                raise PortfolioError("each project must be an object")
            pid = cls._text(item.get("project_id"), "project_id")
            if pid in ids:
                raise PortfolioError("project IDs must be unique")
            ids.add(pid)
            domain = cls._text(item.get("domain"), "domain")
            cost = item.get("cost")
            if isinstance(cost, bool) or not isinstance(cost, (int,float)) or not math.isfinite(float(cost)) or cost <= 0:
                raise PortfolioError("project cost must be finite and positive")
            dependencies = item.get("dependencies", [])
            if not isinstance(dependencies, list) or any(not isinstance(x,str) or not x.strip() for x in dependencies):
                raise PortfolioError("dependencies must be a list of project IDs")
            if pid in dependencies or len(dependencies) != len(set(dependencies)):
                raise PortfolioError("self-dependencies and duplicate dependencies are invalid")
            dims = {d:_unit(item.get(d), d+" for "+pid) for d in DIMENSIONS}
            risk = _unit(item.get("risk"), "risk for "+pid)
            provenance = item.get("evidence_refs", [])
            if not isinstance(provenance, list) or any(not isinstance(x,str) or not x.strip() for x in provenance):
                raise PortfolioError("evidence_refs must be a list of non-empty strings")
            base = sum(normalized_weights[d]*dims[d] for d in DIMENSIONS)
            utility = base * (1.0-risk)
            result.append({"project_id":pid,"domain":domain,"cost":float(cost),
                "dependencies":dependencies,**dims,"risk":risk,"evidence_refs":provenance,
                "weighted_benefit":base,"risk_adjusted_utility":utility,
                "utility_per_cost":utility/float(cost)})
        by_id = {p["project_id"]:p for p in result}
        for p in result:
            missing = sorted(set(p["dependencies"])-set(by_id))
            if missing:
                raise PortfolioError("unknown dependencies for "+p["project_id"]+": "+", ".join(missing))
        cls._check_acyclic(by_id)
        return result, normalized_weights

    @staticmethod
    def _check_acyclic(by_id):
        visiting, visited = set(), set()
        def visit(pid):
            if pid in visiting:
                raise PortfolioError("project dependency graph contains a cycle")
            if pid in visited:
                return
            visiting.add(pid)
            for dep in by_id[pid]["dependencies"]:
                visit(dep)
            visiting.remove(pid)
            visited.add(pid)
        for pid in sorted(by_id):
            visit(pid)

    @staticmethod
    def _dependency_closure(pid, by_id, already_selected):
        closure, visiting = [], set()
        def add(current):
            if current in already_selected or current in closure:
                return
            if current in visiting:
                raise PortfolioError("dependency cycle detected")
            visiting.add(current)
            for dep in by_id[current]["dependencies"]:
                add(dep)
            visiting.remove(current)
            closure.append(current)
        add(pid)
        return closure

    def optimize(self, *, portfolio_id, projects, budget, weights,
                 max_projects_per_domain=None, preregistered_policy=None,
                 now=None):
        portfolio_id = self._text(portfolio_id, "portfolio_id")
        if isinstance(budget, bool) or not isinstance(budget,(int,float)) or not math.isfinite(float(budget)) or budget < 0:
            raise PortfolioError("budget must be finite and non-negative")
        if max_projects_per_domain is not None and (
            isinstance(max_projects_per_domain,bool) or not isinstance(max_projects_per_domain,int) or max_projects_per_domain < 1):
            raise PortfolioError("max_projects_per_domain must be a positive integer")
        if preregistered_policy is None:
            preregistered_policy = {}
        if not isinstance(preregistered_policy,dict):
            raise PortfolioError("preregistered_policy must be an object")
        normalized, normalized_weights = self._normalize(projects, weights)
        by_id = {p["project_id"]:p for p in normalized}
        selected, selected_set, domain_counts = [], set(), {}
        remaining_budget = float(budget)
        rejected = {}

        while True:
            choices = []
            for candidate in normalized:
                pid = candidate["project_id"]
                if pid in selected_set:
                    continue
                package = self._dependency_closure(pid, by_id, selected_set)
                package_projects = [by_id[x] for x in package]
                package_cost = sum(x["cost"] for x in package_projects)
                package_utility = sum(x["risk_adjusted_utility"] for x in package_projects)
                package_domains = {}
                for p in package_projects:
                    package_domains[p["domain"]] = package_domains.get(p["domain"],0)+1
                if package_cost > remaining_budget + 1e-12:
                    continue
                if max_projects_per_domain is not None and any(
                    domain_counts.get(d,0)+count > max_projects_per_domain
                    for d,count in package_domains.items()):
                    continue
                ratio = package_utility/package_cost if package_cost else 0.0
                choices.append((ratio,package_utility,-package_cost,pid,package))
            if not choices:
                break
            choices.sort(key=lambda x:(-x[0],-x[1],-x[2],x[3]))
            ratio, utility, neg_cost, pid, package = choices[0]
            package_cost = -neg_cost
            for project_id in package:
                p=by_id[project_id]
                selected.append({**p,"selection_order":len(selected)+1,
                    "selection_reason":"HIGHEST_REMAINING_DEPENDENCY_CLOSED_UTILITY_PER_COST"})
                selected_set.add(project_id)
                domain_counts[p["domain"]]=domain_counts.get(p["domain"],0)+1
            remaining_budget -= package_cost

        for p in normalized:
            if p["project_id"] not in selected_set:
                if p["cost"] > budget:
                    reason="PROJECT_COST_EXCEEDS_TOTAL_BUDGET"
                elif max_projects_per_domain is not None and domain_counts.get(p["domain"],0)>=max_projects_per_domain:
                    reason="DOMAIN_CAP_REACHED_OR_DEPENDENCY_PACKAGE_INFEASIBLE"
                else:
                    reason="NOT_SELECTED_WITHIN_GREEDY_PORTFOLIO_ALLOCATION"
                rejected[p["project_id"]]=reason

        timestamp=now or datetime.now(timezone.utc)
        if not isinstance(timestamp,datetime) or timestamp.tzinfo is None:
            raise PortfolioError("now must be timezone-aware")
        total_cost=sum(x["cost"] for x in selected)
        total_utility=sum(x["risk_adjusted_utility"] for x in selected)
        report={
            "schema":"imia.research-portfolio-optimization/1.0",
            "report_id":str(uuid.uuid4()),"portfolio_id":portfolio_id,
            "budget":float(budget),"allocated_cost":total_cost,
            "unallocated_budget":max(0.0,float(budget)-total_cost),
            "budget_utilization":total_cost/float(budget) if budget else 0.0,
            "scoring_weights":normalized_weights,
            "preregistered_policy":preregistered_policy,
            "preregistered_policy_digest":hashlib.sha256(_canonical(preregistered_policy).encode()).hexdigest(),
            "selection_method":"GREEDY_DEPENDENCY_CLOSED_RISK_ADJUSTED_UTILITY_PER_COST",
            "selected_count":len(selected),"selected_projects":selected,
            "selected_project_ids":[x["project_id"] for x in selected],
            "domain_allocation":domain_counts,"total_risk_adjusted_utility":total_utility,
            "not_selected":rejected,
            "candidate_rankings":sorted(
                [{"project_id":p["project_id"],"domain":p["domain"],
                  "risk_adjusted_utility":p["risk_adjusted_utility"],
                  "utility_per_cost":p["utility_per_cost"],"cost":p["cost"]}
                 for p in normalized],
                key=lambda x:(-x["utility_per_cost"],x["project_id"])),
            "decision":"HUMAN_REVIEW_AND_RESOURCE_AUTHORIZATION_REQUIRED",
            "resources_committed":False,"projects_started":False,
            "claim_state_changed":False,"scientific_resolution_established":False,
            "epistemic_limits":[
                "All benefit, risk, feasibility, urgency, novelty, impact, evidence-gap, and information-gain scores are caller-supplied judgments.",
                "Weights encode declared policy preferences and do not represent objective scientific value.",
                "The greedy dependency-closed allocation is deterministic but is not guaranteed to find a globally optimal portfolio.",
                "Dependency relationships and project costs are accepted as declared and are not independently verified.",
                "Evidence references are provenance pointers, not proof of evidence quality or correctness.",
                "No budget is committed, project is launched, or claim state changed by this module."
            ],
            "created_at":timestamp.astimezone(timezone.utc).isoformat()
        }
        _canonical(report)
        row=self.db.execute("SELECT record_hash FROM research_portfolio_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous=row[0] if row else self.GENESIS
        record_hash=hashlib.sha256(_canonical({"report":report,"previous_hash":previous}).encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT INTO research_portfolio_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                (report["report_id"],_canonical(report),previous,record_hash,report["created_at"]))
        return {**report,"previous_hash":previous,"record_hash":record_hash}

    def verify_ledger(self):
        previous=self.GENESIS; checked=0
        for raw,prev,stored in self.db.execute("SELECT report_json,previous_hash,record_hash FROM research_portfolio_reports ORDER BY seq"):
            actual=hashlib.sha256(_canonical({"report":json.loads(raw),"previous_hash":prev}).encode()).hexdigest()
            if prev!=previous or actual!=stored:
                return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous=stored; checked+=1
        return {"valid":True,"records_checked":checked,"head_hash":previous}

    def close(self):
        self.db.close()
