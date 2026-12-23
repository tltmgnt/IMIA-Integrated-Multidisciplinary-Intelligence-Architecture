"""M46: provenance-preserving synthesis across comparable experiments.

This module performs descriptive evidence aggregation only. It does not perform
statistical meta-analysis, causal inference, or automatic scientific adjudication.
"""
import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone

HEX64 = re.compile(r"^[0-9a-f]{64}$")
GENESIS = "0" * 64


class EvidenceSynthesisError(ValueError):
    """Invalid study input or synthesis request."""


def _json(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise EvidenceSynthesisError("finite JSON-compatible values required")


def _req(value, field):
    if not isinstance(value, str) or not value.strip():
        raise EvidenceSynthesisError(field + " must be non-empty text")
    return value.strip()


def _time(value, field):
    _req(value, field)
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise EvidenceSynthesisError(field + " must be timezone-aware ISO-8601")
    if dt.tzinfo is None:
        raise EvidenceSynthesisError(field + " must include timezone")
    return dt.astimezone(timezone.utc).isoformat()


def _sha(value, field):
    if not isinstance(value, str) or not HEX64.fullmatch(value):
        raise EvidenceSynthesisError(field + " must be lowercase SHA-256")
    return value


class AutonomousCrossExperimentEvidenceSynthesis:
    """Descriptive cross-experiment evidence synthesis with immutable provenance."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS syntheses(
          synthesis_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL,
          previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL);
        """)
        for table in ("syntheses", "events"):
            for op in ("UPDATE", "DELETE"):
                self.db.execute(
                    f"CREATE TRIGGER IF NOT EXISTS {table}_no_{op.lower()} "
                    f"BEFORE {op} ON {table} BEGIN SELECT RAISE(ABORT,'{table} are append-only'); END"
                )
        self.db.commit()

    def _event(self, event):
        payload = _json(event)
        row = self.db.execute("SELECT record_hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        previous = row[0] if row else GENESIS
        digest = hashlib.sha256((previous + payload).encode()).hexdigest()
        self.db.execute("INSERT INTO events(payload,previous_hash,record_hash) VALUES(?,?,?)",
                        (payload, previous, digest))
        return digest

    @staticmethod
    def _load_study(study):
        if not isinstance(study, dict):
            raise EvidenceSynthesisError("each study must be an object")
        required = ("m44_engine", "experiment_id", "outcome_id", "m45_engine", "replication_ids")
        if any(k not in study for k in required):
            raise EvidenceSynthesisError("study requires M44/M45 engines, experiment/outcome IDs and replication IDs")
        m44, m45 = study["m44_engine"], study["m45_engine"]
        exp_id, out_id = _req(study["experiment_id"], "experiment_id"), _req(study["outcome_id"], "outcome_id")
        try:
            experiment, outcome = m44.get_experiment(exp_id), m44.get_outcome(out_id)
        except Exception as exc:
            raise EvidenceSynthesisError("registered M44 experiment and outcome required") from exc
        if experiment.get("schema") != "imia.discriminating-experiment-plan/1.0":
            raise EvidenceSynthesisError("unsupported M44 experiment schema")
        if outcome.get("schema") != "imia.experimental-outcome/1.0":
            raise EvidenceSynthesisError("unsupported M44 outcome schema")
        if outcome.get("experiment_id") != exp_id or outcome.get("experiment_digest") != experiment.get("digest"):
            raise EvidenceSynthesisError("outcome does not bind exact experiment digest")
        if not isinstance(study["replication_ids"], list) or not study["replication_ids"]:
            raise EvidenceSynthesisError("at least one replication is required per study")
        if len(set(study["replication_ids"])) != len(study["replication_ids"]):
            raise EvidenceSynthesisError("duplicate replication IDs in study")
        reps = []
        for rid in study["replication_ids"]:
            try:
                rep = m45.get_replication(_req(rid, "replication_id"))
            except Exception as exc:
                raise EvidenceSynthesisError("registered M45 replication required") from exc
            if rep.get("schema") != "imia.experimental-replication/1.0":
                raise EvidenceSynthesisError("unsupported replication schema")
            if (rep.get("experiment_id") != exp_id or rep.get("outcome_id") != out_id
                    or rep.get("experiment_digest") != experiment.get("digest")
                    or rep.get("original_outcome_digest") != outcome.get("digest")):
                raise EvidenceSynthesisError("replication must bind this exact experiment and outcome")
            reps.append(rep)
        proposal = adjudication = None
        if study.get("proposal_id") is not None:
            try:
                proposal = m45.get_proposal(_req(study["proposal_id"], "proposal_id"))
            except Exception as exc:
                raise EvidenceSynthesisError("registered M45 proposal required") from exc
            if (proposal.get("experiment_id") != exp_id or proposal.get("outcome_id") != out_id
                    or proposal.get("experiment_digest") != experiment.get("digest")
                    or proposal.get("outcome_digest") != outcome.get("digest")):
                raise EvidenceSynthesisError("proposal source digests do not match study")
        if study.get("adjudication_id") is not None:
            if proposal is None:
                raise EvidenceSynthesisError("adjudication requires its proposal")
            try:
                adjudication = m45.get_adjudication(_req(study["adjudication_id"], "adjudication_id"))
            except Exception as exc:
                raise EvidenceSynthesisError("registered M45 adjudication required") from exc
            if adjudication.get("proposal_id") != proposal["proposal_id"] or adjudication.get("proposal_digest") != proposal["digest"]:
                raise EvidenceSynthesisError("adjudication must bind exact proposal digest")
        return experiment, outcome, reps, proposal, adjudication

    def synthesize(self, *, studies, synthesis_id, question, synthesis_method,
                   inclusion_rationale, exclusions, analyst, synthesized_at):
        if not isinstance(studies, list) or len(studies) < 2:
            raise EvidenceSynthesisError("at least two independent experiment records required")
        if not isinstance(exclusions, list):
            raise EvidenceSynthesisError("exclusions must be a list")
        loaded = [self._load_study(s) for s in studies]
        experiment_ids = [x[0]["experiment_id"] for x in loaded]
        if len(set(experiment_ids)) != len(experiment_ids):
            raise EvidenceSynthesisError("each study must refer to a distinct experiment")
        first = loaded[0][0]
        for exp, _, _, _, _ in loaded[1:]:
            if (exp.get("observable"), exp.get("conditions")) != (first.get("observable"), first.get("conditions")):
                raise EvidenceSynthesisError("cross-study synthesis requires matching observable and conditions")
        study_rows, all_observations = [], []
        outcome_counts = {}
        statuses = {"VERIFIED": 0, "UNVERIFIED": 0, "DISPUTED": 0}
        deviations = 0
        for exp, outcome, reps, proposal, adjudication in loaded:
            obs = [{"kind": "ORIGINAL", "record_id": outcome["outcome_id"],
                    "outcome": outcome["observed_outcome"],
                    "verification_status": outcome["verification_status"],
                    "deviations": outcome["deviations"], "digest": outcome["digest"]}]
            for rep in reps:
                obs.append({"kind": "REPLICATION", "record_id": rep["replication_id"],
                            "outcome": rep["observed_outcome"],
                            "verification_status": rep["verification_status"],
                            "deviations": rep["deviations"], "assessment": rep["assessment"],
                            "digest": rep["digest"]})
            for item in obs:
                outcome_counts[item["outcome"]] = outcome_counts.get(item["outcome"], 0) + 1
                statuses[item["verification_status"]] += 1
                deviations += len(item["deviations"])
                all_observations.append({**item, "experiment_id": exp["experiment_id"]})
            assessments = [r["assessment"] for r in reps]
            clean_agreements = sum(1 for x in assessments if x == "REPLICATION_AGREES")
            clean_disagreements = sum(1 for x in assessments if x == "REPLICATION_DISAGREES")
            study_rows.append({
                "experiment_id": exp["experiment_id"], "experiment_digest": exp["digest"],
                "outcome_id": outcome["outcome_id"], "outcome_digest": outcome["digest"],
                "original_outcome": outcome["observed_outcome"],
                "original_verification_status": outcome["verification_status"],
                "replications": [{"replication_id": r["replication_id"], "digest": r["digest"],
                                  "assessment": r["assessment"], "replicator_id": r["replicator_id"]}
                                 for r in reps],
                "clean_replication_agreements": clean_agreements,
                "clean_replication_disagreements": clean_disagreements,
                "proposal_ref": ({"proposal_id": proposal["proposal_id"], "digest": proposal["digest"]}
                                 if proposal else None),
                "adjudication_ref": ({"adjudication_id": adjudication["adjudication_id"],
                                      "digest": adjudication["digest"],
                                      "decision": adjudication["decision"]} if adjudication else None),
            })
        total = len(all_observations)
        distinct_outcomes = len(outcome_counts)
        if statuses["DISPUTED"]:
            consistency = "DISPUTED_EVIDENCE_PRESENT"
        elif deviations:
            consistency = "DEVIATION_HETEROGENEITY_REQUIRES_REVIEW"
        elif distinct_outcomes > 1:
            consistency = "CROSS_EXPERIMENT_OUTCOME_HETEROGENEITY"
        elif statuses["UNVERIFIED"]:
            consistency = "SAME_RECORDED_OUTCOME_BUT_UNVERIFIED_EVIDENCE"
        else:
            consistency = "SAME_RECORDED_OUTCOME_ACROSS_INCLUDED_RECORDS"
        record = {
            "schema": "imia.cross-experiment-evidence-synthesis/1.0",
            "synthesis_id": _req(synthesis_id, "synthesis_id"),
            "question": _req(question, "question"),
            "observable": first["observable"], "conditions": first["conditions"],
            "synthesis_method": _req(synthesis_method, "synthesis_method"),
            "inclusion_rationale": _req(inclusion_rationale, "inclusion_rationale"),
            "exclusions": [_req(x, "exclusion") for x in exclusions],
            "studies": study_rows, "observations": all_observations,
            "descriptive_outcome_counts": dict(sorted(outcome_counts.items())),
            "observation_count": total, "experiment_count": len(study_rows),
            "replication_count": sum(len(x[2]) for x in loaded),
            "verification_status_counts": statuses, "declared_deviation_count": deviations,
            "consistency_assessment": consistency,
            "synthesis_status": "DESCRIPTIVE_SYNTHESIS_NOT_SCIENTIFIC_PROOF",
            "analyst": _req(analyst, "analyst"),
            "synthesized_at": _time(synthesized_at, "synthesized_at"),
            "limitations": [
                "Counts are descriptive; no weighted statistical meta-analysis or effect-size pooling is performed.",
                "Experiments are included only when observable and declared conditions match exactly.",
                "Evidence labels, experiment records, identities, and attestations are caller-supplied and not externally authenticated.",
                "A repeated outcome is not proof, causal evidence, or a guarantee of reproducibility.",
                "No theory, claim, or TECT-X state is automatically promoted, rejected, revised, or mutated.",
            ],
        }
        payload = _json(record)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        with self.db:
            sid = record["synthesis_id"]
            if self.db.execute("SELECT 1 FROM syntheses WHERE synthesis_id=?", (sid,)).fetchone():
                raise EvidenceSynthesisError("synthesis_id already exists")
            self.db.execute("INSERT INTO syntheses VALUES(?,?,?)", (sid, payload, digest))
            self._event({"type": "CROSS_EXPERIMENT_SYNTHESIS_RECORDED",
                         "synthesis_id": sid, "digest": digest,
                         "experiment_count": len(study_rows), "observation_count": total,
                         "consistency_assessment": consistency})
        return {**record, "digest": digest}

    def get_synthesis(self, synthesis_id):
        row = self.db.execute("SELECT payload,digest FROM syntheses WHERE synthesis_id=?",
                              (_req(synthesis_id, "synthesis_id"),)).fetchone()
        if not row:
            raise EvidenceSynthesisError("unknown synthesis_id")
        return {**json.loads(row[0]), "digest": row[1]}

    def verify_event_ledger(self):
        previous, count = GENESIS, 0
        for payload, stored_previous, stored_hash in self.db.execute(
                "SELECT payload,previous_hash,record_hash FROM events ORDER BY seq"):
            if stored_previous != previous or hashlib.sha256((previous + payload).encode()).hexdigest() != stored_hash:
                return {"valid": False}
            previous, count = stored_hash, count + 1
        return {"valid": True, "event_count": count, "final_hash": previous}

    def close(self):
        self.db.close()
