"""Independent-study synthesis and replication diagnostics.

Uses inverse-variance fixed-effect and DerSimonian-Laird random-effects
meta-analysis for comparable study-level estimates. Statistical pooling does
not establish independence, causal validity, or scientific truth.
"""
import hashlib
import json
import math
import sqlite3
import uuid
from datetime import datetime, timezone


class MetaAnalysisError(ValueError):
    """Invalid study set, analysis plan, or synthesis request."""


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise MetaAnalysisError("inputs must be finite JSON-compatible values")


def _finite(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise MetaAnalysisError(field + " must be a finite number")
    return float(value)


def _pool(studies):
    weights = [1.0 / (s["standard_error"] ** 2) for s in studies]
    total = sum(weights)
    mean = sum(w * s["effect"] for w, s in zip(weights, studies)) / total
    se = math.sqrt(1.0 / total)
    return mean, se, weights


class ScientificReplicationMetaAnalyzer:
    GENESIS = "0" * 64

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS replication_meta_reports(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS replication_meta_no_update
        BEFORE UPDATE ON replication_meta_reports BEGIN SELECT RAISE(ABORT,'append-only'); END;
        CREATE TRIGGER IF NOT EXISTS replication_meta_no_delete
        BEFORE DELETE ON replication_meta_reports BEGIN SELECT RAISE(ABORT,'append-only'); END;
        """)
        self.db.commit()

    def analyze(self, *, synthesis_id, studies, preregistered_plan,
                expected_direction="POSITIVE", now=None):
        if not isinstance(synthesis_id, str) or not synthesis_id.strip():
            raise MetaAnalysisError("synthesis_id must be non-empty text")
        if expected_direction not in {"POSITIVE", "NEGATIVE", "NONZERO"}:
            raise MetaAnalysisError("expected_direction must be POSITIVE, NEGATIVE, or NONZERO")
        if not isinstance(preregistered_plan, dict) or not preregistered_plan:
            raise MetaAnalysisError("preregistered analysis plan required")
        if not isinstance(studies, list) or len(studies) < 2:
            raise MetaAnalysisError("at least two independent study records are required")

        normalized = []
        ids, cohorts, datasets = set(), set(), set()
        for item in studies:
            if not isinstance(item, dict):
                raise MetaAnalysisError("each study must be an object")
            sid, cohort, dataset = item.get("study_id"), item.get("cohort_id"), item.get("dataset_digest")
            for value, field in ((sid, "study_id"), (cohort, "cohort_id"), (dataset, "dataset_digest")):
                if not isinstance(value, str) or not value.strip():
                    raise MetaAnalysisError(field + " must be non-empty text")
            if sid in ids:
                raise MetaAnalysisError("duplicate study_id")
            if cohort in cohorts:
                raise MetaAnalysisError("duplicate cohort_id: overlapping or non-independent cohorts must not be pooled as independent")
            if dataset in datasets:
                raise MetaAnalysisError("duplicate dataset_digest: duplicate dataset detected")
            ids.add(sid); cohorts.add(cohort); datasets.add(dataset)
            effect = _finite(item.get("effect"), "effect")
            se = _finite(item.get("standard_error"), "standard_error")
            if se <= 0:
                raise MetaAnalysisError("standard_error must be greater than zero")
            normalized.append({"study_id":sid, "cohort_id":cohort,
                "dataset_digest":dataset, "effect":effect, "standard_error":se,
                "sample_size":item.get("sample_size"),
                "method":item.get("method", "UNSPECIFIED"),
                "provenance_ref":item.get("provenance_ref")})

        fixed, fixed_se, fixed_weights = _pool(normalized)
        q = sum(w * (s["effect"] - fixed) ** 2 for w, s in zip(fixed_weights, normalized))
        df = len(normalized) - 1
        c = sum(fixed_weights) - sum(w*w for w in fixed_weights) / sum(fixed_weights)
        tau2 = max(0.0, (q - df) / c) if c > 0 else 0.0
        random_weights = [1.0 / (s["standard_error"]**2 + tau2) for s in normalized]
        random_total = sum(random_weights)
        pooled = sum(w*s["effect"] for w,s in zip(random_weights, normalized)) / random_total
        pooled_se = math.sqrt(1.0 / random_total)
        ci = [pooled - 1.96*pooled_se, pooled + 1.96*pooled_se]
        i2 = max(0.0, (q-df)/q) * 100.0 if q > 0 else 0.0

        study_results = []
        for s in normalized:
            lo = s["effect"] - 1.96*s["standard_error"]
            hi = s["effect"] + 1.96*s["standard_error"]
            direction = "POSITIVE" if s["effect"] > 0 else ("NEGATIVE" if s["effect"] < 0 else "ZERO")
            study_results.append({**s, "confidence_interval_95_normal_approximation":[lo,hi],
                "direction":direction,
                "study_interval_excludes_zero": lo > 0 or hi < 0,
                "overlaps_pooled_interval": not (hi < ci[0] or lo > ci[1])})

        loo = []
        for excluded in normalized:
            remaining = [s for s in normalized if s["study_id"] != excluded["study_id"]]
            estimate, se_fixed, w_fixed = _pool(remaining)
            q_loo = sum(w*(s["effect"]-estimate)**2 for w,s in zip(w_fixed,remaining))
            c_loo = sum(w_fixed)-sum(w*w for w in w_fixed)/sum(w_fixed)
            tau_loo = max(0.0,(q_loo-(len(remaining)-1))/c_loo) if c_loo>0 else 0.0
            rw = [1.0/(s["standard_error"]**2+tau_loo) for s in remaining]
            re = sum(w*s["effect"] for w,s in zip(rw,remaining))/sum(rw)
            rse = math.sqrt(1.0/sum(rw))
            loo.append({"excluded_study_id":excluded["study_id"],
                "pooled_effect":re,"standard_error":rse,
                "confidence_interval_95_normal_approximation":[re-1.96*rse,re+1.96*rse],
                "absolute_shift_from_full_estimate":abs(re-pooled)})

        if expected_direction == "POSITIVE":
            concordant = sum(s["effect"] > 0 for s in normalized)
        elif expected_direction == "NEGATIVE":
            concordant = sum(s["effect"] < 0 for s in normalized)
        else:
            concordant = sum(s["effect"] != 0 for s in normalized)
        direction_rate = concordant / len(normalized)
        all_direction_concordant = concordant == len(normalized)
        report_state = ("DIRECTIONALLY_CONSISTENT" if all_direction_concordant
                        else "CROSS_STUDY_DIRECTIONAL_DISAGREEMENT")
        if ci[0] <= 0 <= ci[1]:
            pooled_interpretation = "POOLED_INTERVAL_INCLUDES_NULL"
        else:
            pooled_interpretation = "POOLED_INTERVAL_EXCLUDES_NULL"

        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise MetaAnalysisError("now must be timezone-aware")
        report = {
            "schema":"imia.scientific-replication-meta-analysis/1.0",
            "report_id":str(uuid.uuid4()), "synthesis_id":synthesis_id.strip(),
            "preregistered_plan":preregistered_plan,
            "preregistered_plan_digest":hashlib.sha256(_canonical(preregistered_plan).encode()).hexdigest(),
            "expected_direction":expected_direction,
            "study_count":len(normalized), "studies":study_results,
            "fixed_effect":{"estimate":fixed,"standard_error":fixed_se,
                "confidence_interval_95_normal_approximation":[fixed-1.96*fixed_se,fixed+1.96*fixed_se]},
            "random_effects_der_simonian_laird":{"estimate":pooled,"standard_error":pooled_se,
                "confidence_interval_95_normal_approximation":ci,"tau_squared":tau2},
            "heterogeneity":{"cochran_q":q,"degrees_of_freedom":df,
                "i_squared_percent":i2,"between_study_variance_tau_squared":tau2},
            "replication_consistency":{"state":report_state,
                "directionally_concordant_studies":concordant,
                "directional_concordance_rate":direction_rate,
                "all_studies_directionally_concordant":all_direction_concordant},
            "pooled_interpretation":pooled_interpretation,
            "leave_one_study_out":loo,
            "most_influential_by_leave_one_out_shift":max(loo,key=lambda x:x["absolute_shift_from_full_estimate"]),
            "epistemic_limits":[
                "Study independence is screened using caller-supplied cohort IDs and dataset digests; it is not independently verified.",
                "Study-level effects and standard errors are accepted as supplied and are not recalculated from participant-level data.",
                "DerSimonian-Laird is a conventional moment estimator and can be unstable with few studies or substantial heterogeneity.",
                "Normal-approximation intervals may be poorly calibrated for small numbers of studies.",
                "I-squared is descriptive and does not identify the source of heterogeneity.",
                "Directional agreement is not equivalent to successful replication; protocols, populations, measurements, and bias may differ.",
                "This engine does not establish causal validity, publication-bias absence, or scientific truth.",
                "No evidence registry or claim state is modified."
            ],
            "claim_state_changed":False, "scientific_resolution_established":False,
            "created_at":timestamp.astimezone(timezone.utc).isoformat()
        }
        _canonical(report)
        row=self.db.execute("SELECT record_hash FROM replication_meta_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous=row[0] if row else self.GENESIS
        record_hash=hashlib.sha256(_canonical({"report":report,"previous_hash":previous}).encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT INTO replication_meta_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                (report["report_id"],_canonical(report),previous,record_hash,report["created_at"]))
        return {**report,"previous_hash":previous,"record_hash":record_hash}

    def verify_ledger(self):
        previous=self.GENESIS; checked=0
        for raw,prev,stored in self.db.execute("SELECT report_json,previous_hash,record_hash FROM replication_meta_reports ORDER BY seq"):
            actual=hashlib.sha256(_canonical({"report":json.loads(raw),"previous_hash":prev}).encode()).hexdigest()
            if prev != previous or actual != stored:
                return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous=stored; checked+=1
        return {"valid":True,"records_checked":checked,"head_hash":previous}

    def close(self):
        self.db.close()
