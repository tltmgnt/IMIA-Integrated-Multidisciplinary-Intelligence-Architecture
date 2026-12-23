"""Auditable experimental design and intervention planning for IMIA M37.
Plans are proposals, not execution records. Calculations are conditional on supplied assumptions.
"""
import hashlib, json, math, sqlite3
from datetime import datetime, timezone
from statistics import NormalDist


class ExperimentalDesignError(ValueError):
    """Invalid experimental-design input."""


GENESIS = "0" * 64
PLAN_STATE = "PROPOSED_NOT_EXECUTED"


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise ExperimentalDesignError("input must be finite JSON-compatible data")


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ExperimentalDesignError(name + " must be non-empty text")
    return value.strip()


def _number(value, name, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ExperimentalDesignError(name + " must be a finite number")
    if positive and value <= 0:
        raise ExperimentalDesignError(name + " must be greater than zero")
    return float(value)


class ExperimentalDesignEngine:
    """Generate reproducible, constraint-aware experimental proposals."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS experimental_design_reports (
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TRIGGER IF NOT EXISTS experimental_reports_no_update
        BEFORE UPDATE ON experimental_design_reports
        BEGIN SELECT RAISE(ABORT, 'append-only experimental report ledger'); END;
        CREATE TRIGGER IF NOT EXISTS experimental_reports_no_delete
        BEFORE DELETE ON experimental_design_reports
        BEGIN SELECT RAISE(ABORT, 'append-only experimental report ledger'); END;
        """)
        self.db.commit()

    @staticmethod
    def calculate_two_arm_sample_size(*, standard_deviation, minimum_detectable_difference,
                                      alpha=0.05, power=0.80, allocation_ratio=1.0):
        """Approximate n/arm for independent means; ratio = control/treatment."""
        sd = _number(standard_deviation, "standard_deviation", True)
        delta = _number(minimum_detectable_difference, "minimum_detectable_difference", True)
        a, p = _number(alpha, "alpha"), _number(power, "power")
        ratio = _number(allocation_ratio, "allocation_ratio", True)
        if not 0 < a < 1:
            raise ExperimentalDesignError("alpha must be between zero and one")
        if not 0 < p < 1:
            raise ExperimentalDesignError("power must be between zero and one")
        z_alpha = NormalDist().inv_cdf(1 - a / 2)
        z_power = NormalDist().inv_cdf(p)
        nt = math.ceil((z_alpha + z_power) ** 2 * sd ** 2 * (1 + 1 / ratio) / delta ** 2)
        nc = math.ceil(nt * ratio)
        return {"method": "TWO_INDEPENDENT_ARMS_NORMAL_APPROXIMATION",
                "n_treatment": nt, "n_control": nc, "total_n": nt + nc,
                "inputs": {"standard_deviation": sd, "minimum_detectable_difference": delta,
                           "alpha": a, "power": p, "allocation_ratio_control_over_treatment": ratio},
                "limitations": ["Assumes independent observations and common standard deviation.",
                    "No adjustment for clustering, repeated measures, multiplicity, attrition, finite populations, or non-normal outcomes.",
                    "Requires domain and statistical review before protocol use."]}

    @staticmethod
    def expected_information_gain(scenarios):
        """Expected KL divergence (nats) from supplied prior-predictive scenarios."""
        if not isinstance(scenarios, list) or not scenarios:
            raise ExperimentalDesignError("scenarios must be a non-empty list")
        rows, keys, ptotal = [], None, 0.0
        for item in scenarios:
            if not isinstance(item, dict):
                raise ExperimentalDesignError("each scenario must be an object")
            p = _number(item.get("probability"), "scenario probability")
            if p < 0:
                raise ExperimentalDesignError("scenario probabilities cannot be negative")
            posterior = item.get("posterior")
            if not isinstance(posterior, dict) or not posterior:
                raise ExperimentalDesignError("each scenario requires a posterior distribution")
            if keys is None:
                keys = set(posterior)
            if set(posterior) != keys:
                raise ExperimentalDesignError("posterior distributions must use identical hypothesis keys")
            values = {k: _number(v, "posterior probability") for k, v in posterior.items()}
            if any(v < 0 for v in values.values()) or not math.isclose(sum(values.values()), 1, abs_tol=1e-9):
                raise ExperimentalDesignError("each posterior must be normalized")
            rows.append((p, values))
            ptotal += p
        if not math.isclose(ptotal, 1, abs_tol=1e-9):
            raise ExperimentalDesignError("scenario probabilities must sum to one")
        prior = {k: sum(p * post[k] for p, post in rows) for k in sorted(keys)}
        eig = sum(p * sum(v * math.log(v / prior[k]) for k, v in post.items()
                          if v > 0 and prior[k] > 0) for p, post in rows)
        return {"expected_information_gain_nats": max(0.0, eig),
                "prior_predictive_distribution": prior, "scenario_count": len(rows),
                "status": "MODEL_BASED_EXPECTATION_NOT_OBSERVATION",
                "warning": "Conditional on supplied scenario probabilities and posterior model; not measured evidence."}

    @staticmethod
    def validate_design(design, constraints):
        errors = []
        if not isinstance(design, dict):
            return ["design must be an object"]
        for field in ("design_id", "design_type", "primary_outcome", "duration"):
            if not isinstance(design.get(field), str) or not design[field].strip():
                errors.append(field + " must be non-empty text")
        arms = design.get("arms")
        if not isinstance(arms, list) or len(arms) < 2:
            errors.append("at least two arms are required")
        else:
            ids = [a.get("arm_id") for a in arms if isinstance(a, dict)]
            if len(ids) != len(arms) or any(not isinstance(x, str) or not x for x in ids):
                errors.append("every arm requires an arm_id")
            elif len(set(ids)) != len(ids):
                errors.append("arm identifiers must be unique")
            if not any(isinstance(a, dict) and a.get("role") == "CONTROL" for a in arms):
                errors.append("a control arm is required")
            if not any(isinstance(a, dict) and a.get("role") in {"TREATMENT", "INTERVENTION"} for a in arms):
                errors.append("a treatment or intervention arm is required")
        if not isinstance(constraints, dict):
            errors.append("constraints must be an object")
        else:
            if constraints.get("max_cost") is not None:
                try:
                    limit = _number(constraints["max_cost"], "max_cost")
                    cost = _number(design.get("estimated_cost"), "estimated_cost")
                    if limit < 0 or cost < 0:
                        errors.append("cost values cannot be negative")
                    elif cost > limit:
                        errors.append("design exceeds max_cost")
                except ExperimentalDesignError as exc:
                    errors.append(str(exc))
            allowed = constraints.get("allowed_design_types")
            if allowed is not None and design.get("design_type") not in allowed:
                errors.append("design_type is not permitted by constraints")
            prohibited = set(constraints.get("prohibited_interventions", []))
            used = {a.get("intervention_id") for a in arms if isinstance(a, dict)}
            if prohibited & used:
                errors.append("design includes a prohibited intervention")
        return errors

    def design_experiment(self, *, campaign_id, causal_report, candidate_hypotheses,
                          candidate_designs, constraints, upstream_report_digest=None, now=None):
        campaign_id = _text(campaign_id, "campaign_id")
        if not isinstance(causal_report, dict) or causal_report.get("schema") != "imia.autonomous-causal-discovery/1.0":
            raise ExperimentalDesignError("a valid M36 causal discovery report is required")
        upstream_id = _text(causal_report.get("report_id"), "causal_report.report_id")
        if not isinstance(candidate_hypotheses, list) or not candidate_hypotheses:
            raise ExperimentalDesignError("candidate_hypotheses must be a non-empty list")
        hypotheses = []
        for h in candidate_hypotheses:
            if not isinstance(h, dict) or h.get("status") not in {"UNVERIFIED_HYPOTHESIS", "PROPOSED", "UNVERIFIED"}:
                raise ExperimentalDesignError("only proposed or unverified hypotheses may enter design")
            hypotheses.append({"hypothesis_id": _text(h.get("hypothesis_id"), "hypothesis_id"),
                               "statement": _text(h.get("statement"), "hypothesis.statement"),
                               "status": h["status"]})
        if not isinstance(candidate_designs, list) or not candidate_designs:
            raise ExperimentalDesignError("candidate_designs must be a non-empty list")
        if not isinstance(constraints, dict):
            raise ExperimentalDesignError("constraints must be an object")
        evaluated = []
        for d in candidate_designs:
            errors = self.validate_design(d, constraints)
            if errors:
                evaluated.append({"design_id": d.get("design_id") if isinstance(d, dict) else None,
                                  "eligible": False, "validation_errors": errors})
                continue
            row = {"design_id": d["design_id"], "eligible": True, "design": d, "validation_errors": []}
            if d.get("information_gain_scenarios") is not None:
                row["information_gain"] = self.expected_information_gain(d["information_gain_scenarios"])
            if d.get("sample_size_inputs") is not None:
                row["sample_size_plan"] = self.calculate_two_arm_sample_size(**d["sample_size_inputs"])
            evaluated.append(row)
        eligible = [x for x in evaluated if x["eligible"]]
        if not eligible:
            raise ExperimentalDesignError("no candidate design satisfies declared constraints")
        objectives = constraints.get("objectives", [])
        if not isinstance(objectives, list):
            raise ExperimentalDesignError("objectives must be a list")
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise ExperimentalDesignError("now must be timezone-aware")
        created = timestamp.astimezone(timezone.utc).isoformat()
        report = {"schema": "imia.autonomous-experimental-design/1.0",
            "report_id": __import__("uuid").uuid4().hex, "campaign_id": campaign_id, "created_at": created,
            "upstream": {"causal_discovery_report_id": upstream_id,
                         "causal_discovery_report_digest": _digest(causal_report),
                         "provided_upstream_digest": upstream_report_digest},
            "hypotheses": hypotheses, "candidate_designs": evaluated,
            "eligible_design_ids": [x["design_id"] for x in eligible],
            "objectives": objectives, "constraints": constraints,
            "selection": {"selected_design_id": None, "ranking": None,
                          "status": "HUMAN_REVIEW_REQUIRED",
                          "reason": "No design is selected without a declared decision rule and authorized review."},
            "reproducibility": {"protocol_version_required": True, "preregistration_required": True,
                "randomization_seed_recording_required": True, "instrument_calibration_records_required": True,
                "data_dictionary_required": True, "analysis_plan_required": True,
                "deviations_and_exclusions_log_required": True},
            "execution": {"state": PLAN_STATE, "executed": False, "observations_ingested": False,
                          "simulated_results_accepted_as_observations": False},
            "governance": {"causal_claim_accepted": False, "hypothesis_updated": False,
                           "independent_review_required": True, "ethics_and_safety_review_required": True}}
        return self._append(report)

    def _append(self, report):
        payload = _canonical(report)
        row = self.db.execute("SELECT record_hash FROM experimental_design_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous = row[0] if row else GENESIS
        record_hash = hashlib.sha256((previous + payload).encode("utf-8")).hexdigest()
        self.db.execute("INSERT INTO experimental_design_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                        (report["report_id"], payload, previous, record_hash, report["created_at"]))
        self.db.commit()
        report["ledger"] = {"previous_hash": previous, "record_hash": record_hash,
                            "integrity": "HASH_LINKED_APPEND_ONLY"}
        return report

    def verify_ledger(self):
        previous = GENESIS
        rows = self.db.execute("SELECT report_json,previous_hash,record_hash FROM experimental_design_reports ORDER BY seq").fetchall()
        for payload, stored_previous, stored_hash in rows:
            if stored_previous != previous:
                return {"valid": False, "reason": "previous hash mismatch"}
            if hashlib.sha256((previous + payload).encode("utf-8")).hexdigest() != stored_hash:
                return {"valid": False, "reason": "record hash mismatch"}
            previous = stored_hash
        return {"valid": True, "records": len(rows), "final_hash": previous}
