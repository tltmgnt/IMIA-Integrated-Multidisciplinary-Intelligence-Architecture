"""Discriminating experiment design with explicit probabilistic assumptions."""
import hashlib, json, math, sqlite3, uuid
from datetime import datetime, timezone

class ExperimentDesignError(ValueError):
    """Invalid hypothesis set, likelihood model, or experiment design."""

def _canonical(value):
    try: return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError): raise ExperimentDesignError("inputs must be finite JSON-compatible values")

def _entropy(ps):
    return -sum(p * math.log2(p) for p in ps if p > 0)

def _unit(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or not 0 <= value <= 1:
        raise ExperimentDesignError(field + " must be between 0 and 1")
    return float(value)

class DiscriminatingExperimentDesigner:
    GENESIS = "0" * 64
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS experiment_design_reports(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS experiment_design_no_update
        BEFORE UPDATE ON experiment_design_reports BEGIN SELECT RAISE(ABORT,'append-only'); END;
        CREATE TRIGGER IF NOT EXISTS experiment_design_no_delete
        BEFORE DELETE ON experiment_design_reports BEGIN SELECT RAISE(ABORT,'append-only'); END;
        """)
        self.db.commit()

    @staticmethod
    def _text(v, field):
        if not isinstance(v, str) or not v.strip(): raise ExperimentDesignError(field + " must be non-empty text")
        return v.strip()

    @classmethod
    def _hypotheses(cls, hypotheses, priors):
        if not isinstance(hypotheses, list) or len(hypotheses) < 2:
            raise ExperimentDesignError("at least two hypotheses are required")
        ids = [cls._text(x, "hypothesis_id") for x in hypotheses]
        if len(ids) != len(set(ids)): raise ExperimentDesignError("hypothesis IDs must be unique")
        if not isinstance(priors, dict) or set(priors) != set(ids):
            raise ExperimentDesignError("priors must cover every hypothesis exactly")
        p = {h: _unit(priors[h], "prior probability") for h in ids}
        if not math.isclose(sum(p.values()), 1.0, abs_tol=1e-9):
            raise ExperimentDesignError("prior probabilities must sum to 1")
        return ids, p

    @classmethod
    def _score(cls, exp, hids, priors):
        if not isinstance(exp, dict): raise ExperimentDesignError("each experiment must be an object")
        required = ("experiment_id","question","variables","controls","measurement_method","outcome_likelihoods","cost","feasibility","risk")
        for field in required:
            if field not in exp: raise ExperimentDesignError("experiment missing " + field)
        eid = cls._text(exp["experiment_id"], "experiment_id")
        cls._text(exp["question"], "question"); cls._text(exp["measurement_method"], "measurement_method")
        if not isinstance(exp["variables"], list) or not exp["variables"]: raise ExperimentDesignError("variables must be a non-empty list")
        if not isinstance(exp["controls"], list): raise ExperimentDesignError("controls must be a list")
        cost = exp["cost"]
        if isinstance(cost, bool) or not isinstance(cost, (int,float)) or not math.isfinite(float(cost)) or cost <= 0:
            raise ExperimentDesignError("cost must be a finite positive number")
        feasibility = _unit(exp["feasibility"], "feasibility"); risk = _unit(exp["risk"], "risk")
        likelihoods = exp["outcome_likelihoods"]
        if not isinstance(likelihoods, dict) or set(likelihoods) != set(hids):
            raise ExperimentDesignError("likelihoods must cover every hypothesis exactly")
        outcomes = None; normalized = {}
        for h in hids:
            row = likelihoods[h]
            if not isinstance(row, dict) or not row: raise ExperimentDesignError("each hypothesis needs outcome likelihoods")
            if outcomes is None: outcomes = set(row)
            if set(row) != outcomes: raise ExperimentDesignError("all hypotheses must use the same outcomes")
            normalized[h] = {cls._text(k,"outcome"):_unit(v,"likelihood") for k,v in row.items()}
            if not math.isclose(sum(normalized[h].values()),1.0,abs_tol=1e-9):
                raise ExperimentDesignError("likelihoods per hypothesis must sum to 1")
        prior_h = _entropy([priors[h] for h in hids]); expected_h = 0.0; p_out = {}
        for outcome in sorted(outcomes):
            py = sum(priors[h] * normalized[h][outcome] for h in hids); p_out[outcome] = py
            if py > 0:
                posterior = [priors[h] * normalized[h][outcome] / py for h in hids]
                expected_h += py * _entropy(posterior)
        eig = max(0.0, prior_h - expected_h)
        score = eig * feasibility * (1.0-risk) / float(cost)
        return {"experiment_id":eid,"question":exp["question"],"variables":exp["variables"],
          "controls":exp["controls"],"measurement_method":exp["measurement_method"],
          "outcome_likelihoods":normalized,"outcome_probabilities":p_out,"cost":float(cost),
          "feasibility":feasibility,"risk":risk,"expected_information_gain_bits":eig,
          "adjusted_utility_per_cost":score,
          "score_method":"EIG_BITS_X_FEASIBILITY_X_(1-RISK)_DIVIDED_BY_COST",
          "execution_status":"PROPOSED_NOT_EXECUTED"}

    def design(self, *, finding_id, claim_ids, hypotheses, priors, experiments, provenance=None, now=None):
        finding_id = self._text(finding_id,"finding_id")
        if not isinstance(claim_ids,list) or len(claim_ids)<2: raise ExperimentDesignError("at least two claim IDs are required")
        claim_ids=[self._text(x,"claim_id") for x in claim_ids]
        hids,p=self._hypotheses(hypotheses,priors)
        if not isinstance(experiments,list) or not experiments: raise ExperimentDesignError("candidate experiments are required")
        scored=[self._score(x,hids,p) for x in experiments]
        ids=[x["experiment_id"] for x in scored]
        if len(ids)!=len(set(ids)): raise ExperimentDesignError("experiment IDs must be unique")
        scored.sort(key=lambda x:(-x["adjusted_utility_per_cost"],-x["expected_information_gain_bits"],x["cost"],x["experiment_id"]))
        timestamp=now or datetime.now(timezone.utc)
        if not isinstance(timestamp,datetime) or timestamp.tzinfo is None: raise ExperimentDesignError("now must be timezone-aware")
        if provenance is None: provenance={}
        if not isinstance(provenance,dict): raise ExperimentDesignError("provenance must be an object")
        report={"schema":"imia.discriminating-experiment-design/1.0","report_id":str(uuid.uuid4()),
          "finding_id":finding_id,"claim_ids":claim_ids,"hypothesis_ids":hids,"prior_probabilities":p,
          "candidate_count":len(scored),"ranked_experiments":scored,"provenance":provenance,
          "created_at":timestamp.astimezone(timezone.utc).isoformat(),
          "decision":"HUMAN_PROTOCOL_REVIEW_REQUIRED","experiment_executed":False,
          "claim_state_changed":False,"scientific_resolution_established":False,
          "epistemic_limits":[
            "Priors and likelihoods are caller-supplied assumptions, not learned or verified by this engine.",
            "Expected information gain is conditional on the supplied hypothesis and outcome model.",
            "Adjusted utility is a prioritization heuristic, not a universal optimum.",
            "Cost, feasibility, and risk are declared inputs and are not independently validated.",
            "A proposal does not establish causality, reproduce a result, or determine scientific truth.",
            "Execution, evidence registration, and governed claim transitions remain separate operations."]}
        _canonical(report); self._persist(report); return report

    def _persist(self, report):
        row=self.db.execute("SELECT record_hash FROM experiment_design_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous=row[0] if row else self.GENESIS
        record={"report":report,"previous_hash":previous}
        rh=hashlib.sha256(_canonical(record).encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT INTO experiment_design_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
              (report["report_id"],_canonical(report),previous,rh,report["created_at"]))
        return rh

    def verify_ledger(self):
        previous=self.GENESIS; checked=0
        for raw,prev,stored in self.db.execute("SELECT report_json,previous_hash,record_hash FROM experiment_design_reports ORDER BY seq"):
            actual=hashlib.sha256(_canonical({"report":json.loads(raw),"previous_hash":prev}).encode()).hexdigest()
            if prev!=previous or actual!=stored: return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous=stored; checked+=1
        return {"valid":True,"records_checked":checked,"head_hash":previous}
    def close(self): self.db.close()
