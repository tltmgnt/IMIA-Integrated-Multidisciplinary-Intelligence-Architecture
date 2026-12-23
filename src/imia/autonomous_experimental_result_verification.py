"""M45: digest-bound experimental replication and human theory adjudication.

Caller-supplied evidence and attestations are recorded, not authenticated.
No experiment is executed and no upstream theory/claim state is mutated.
"""
import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone

HEX64 = re.compile(r"^[0-9a-f]{64}$")
GENESIS = "0" * 64
DECISIONS = {
    "RETAIN_PENDING_MORE_EVIDENCE", "SUPPORT_PREDICTIVE_COMPATIBILITY",
    "REVISE_THEORY", "SUSPEND_PENDING_REVIEW", "REJECT_THEORY_CANDIDATE",
}


class ExperimentalResultVerificationError(ValueError):
    """Invalid source record, replication, proposal, or adjudication."""


def _json(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise ExperimentalResultVerificationError("finite JSON-compatible values required")


def _req(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ExperimentalResultVerificationError(field + " must be non-empty text")
    return value.strip()


def _time(value, field):
    _req(value, field)
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ExperimentalResultVerificationError(field + " must be timezone-aware ISO-8601")
    if dt.tzinfo is None:
        raise ExperimentalResultVerificationError(field + " must include timezone")
    return dt.astimezone(timezone.utc).isoformat()


def _sha(value, field):
    if not isinstance(value, str) or not HEX64.fullmatch(value):
        raise ExperimentalResultVerificationError(field + " must be lowercase SHA-256")
    return value


class AutonomousExperimentalResultVerification:
    """M44 outcome intake, exact-match replication, and review-gated disposition."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS replications(
          replication_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS proposals(
          proposal_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS adjudications(
          adjudication_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL,
          previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL);
        """)
        for table in ("replications", "proposals", "adjudications", "events"):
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

    def _get(self, table, key, value):
        if table not in {"replications", "proposals", "adjudications"}:
            raise ExperimentalResultVerificationError("unsupported record type")
        row = self.db.execute(f"SELECT payload,digest FROM {table} WHERE {key}=?",
                              (_req(value, key),)).fetchone()
        if not row:
            raise ExperimentalResultVerificationError("unknown " + key)
        return json.loads(row[0]), row[1]

    def _source(self, m44_engine, experiment_id, outcome_id, expected_outcome_digest=None):
        try:
            experiment = m44_engine.get_experiment(_req(experiment_id, "experiment_id"))
            outcome = m44_engine.get_outcome(_req(outcome_id, "outcome_id"))
        except Exception as exc:
            raise ExperimentalResultVerificationError("registered M44 experiment and outcome required") from exc
        if experiment.get("schema") != "imia.discriminating-experiment-plan/1.0":
            raise ExperimentalResultVerificationError("M44 experiment plan schema required")
        if outcome.get("schema") != "imia.experimental-outcome/1.0":
            raise ExperimentalResultVerificationError("M44 experimental outcome schema required")
        if outcome.get("experiment_id") != experiment_id or outcome.get("experiment_digest") != experiment.get("digest"):
            raise ExperimentalResultVerificationError("outcome must bind the exact M44 experiment digest")
        if expected_outcome_digest is not None and outcome.get("digest") != _sha(
                expected_outcome_digest, "expected_outcome_digest"):
            raise ExperimentalResultVerificationError("M44 outcome digest mismatch")
        return experiment, outcome

    def register_replication(self, *, m44_engine, experiment_id, outcome_id,
                             expected_outcome_digest, replication_id, replicator_id,
                             organization, protocol_digest, method, conditions,
                             observed_outcome, evidence_refs, deviations, performed_at,
                             execution_record_ref, independence_attestation,
                             verification_status):
        experiment, original = self._source(m44_engine, experiment_id, outcome_id,
                                            expected_outcome_digest)
        rid = _req(replication_id, "replication_id")
        replicator = _req(replicator_id, "replicator_id")
        if replicator == original.get("observer"):
            raise ExperimentalResultVerificationError("replicator must differ from original observer")
        _sha(protocol_digest, "protocol_digest")
        if not isinstance(evidence_refs, list) or not evidence_refs:
            raise ExperimentalResultVerificationError("replication evidence_refs required")
        refs = []
        for ref in evidence_refs:
            if not isinstance(ref, dict):
                raise ExperimentalResultVerificationError("evidence reference must be an object")
            status = ref.get("verification_status")
            if status not in {"VERIFIED", "UNVERIFIED", "DISPUTED"}:
                raise ExperimentalResultVerificationError("invalid evidence verification status")
            refs.append({
                "evidence_id": _req(ref.get("evidence_id"), "evidence_id"),
                "evidence_digest": _sha(ref.get("evidence_digest"), "evidence_digest"),
                "verification_status": status,
                "source_ref": _req(ref.get("source_ref"), "source_ref"),
            })
        if not isinstance(deviations, list):
            raise ExperimentalResultVerificationError("deviations must be a list")
        deviations = [_req(x, "deviation") for x in deviations]
        if verification_status not in {"VERIFIED", "UNVERIFIED", "DISPUTED"}:
            raise ExperimentalResultVerificationError("invalid replication verification_status")
        prior = self.db.execute("SELECT payload FROM replications").fetchall()
        for (payload,) in prior:
            item = json.loads(payload)
            if item["experiment_id"] == experiment_id and item["replicator_id"] == replicator:
                raise ExperimentalResultVerificationError("replicator already recorded for this experiment")
        exact_match = _req(observed_outcome, "observed_outcome") == original["observed_outcome"]
        if deviations or original.get("deviations"):
            assessment = "DEVIATION_REVIEW_REQUIRED"
        elif verification_status == "DISPUTED" or any(x["verification_status"] == "DISPUTED" for x in refs):
            assessment = "REPLICATION_DISPUTED"
        elif verification_status != "VERIFIED" or any(x["verification_status"] != "VERIFIED" for x in refs):
            assessment = "REPLICATION_UNVERIFIED"
        else:
            assessment = "REPLICATION_AGREES" if exact_match else "REPLICATION_DISAGREES"
        record = {
            "schema": "imia.experimental-replication/1.0",
            "replication_id": rid, "experiment_id": experiment_id,
            "experiment_digest": experiment["digest"], "outcome_id": outcome_id,
            "original_outcome_digest": original["digest"],
            "original_observer": original["observer"], "replicator_id": replicator,
            "organization": _req(organization, "organization"),
            "independence_attestation": _req(independence_attestation, "independence_attestation"),
            "protocol_digest": protocol_digest, "method": _req(method, "method"),
            "conditions": _req(conditions, "conditions"),
            "observed_outcome": _req(observed_outcome, "observed_outcome"),
            "evidence_refs": refs, "deviations": deviations,
            "performed_at": _time(performed_at, "performed_at"),
            "execution_record_ref": _req(execution_record_ref, "execution_record_ref"),
            "verification_status": verification_status,
            "comparison": "EXACT_STRING_MATCH" if exact_match else "EXACT_STRING_MISMATCH",
            "assessment": assessment,
            "limitations": ["Independence is self-attested, not authenticated.",
                            "Evidence digests and verification labels are caller-supplied.",
                            "Comparison uses exact outcome strings; no tolerance or normalization is inferred."],
        }
        payload = _json(record)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        with self.db:
            if self.db.execute("SELECT 1 FROM replications WHERE replication_id=?", (rid,)).fetchone():
                raise ExperimentalResultVerificationError("replication_id already exists")
            self.db.execute("INSERT INTO replications VALUES(?,?,?)", (rid, payload, digest))
            self._event({"type": "REPLICATION_RECORDED", "replication_id": rid, "digest": digest,
                         "original_outcome_digest": original["digest"], "assessment": assessment})
        return {**record, "digest": digest}

    def propose_theory_adjudication(self, *, m44_engine, experiment_id, outcome_id,
                                    replication_ids, proposal_id, rationale, proposed_by,
                                    proposed_at):
        experiment, original = self._source(m44_engine, experiment_id, outcome_id)
        if not isinstance(replication_ids, list) or not replication_ids:
            raise ExperimentalResultVerificationError("at least one replication is required")
        if len(set(replication_ids)) != len(replication_ids):
            raise ExperimentalResultVerificationError("replication IDs must be distinct")
        replications = []
        for rid in replication_ids:
            r, d = self._get("replications", "replication_id", rid)
            if r["experiment_id"] != experiment_id or r["outcome_id"] != outcome_id:
                raise ExperimentalResultVerificationError("replication must bind this experiment and outcome")
            replications.append({**r, "digest": d})
        observations = [{"source": "ORIGINAL", "outcome": original["observed_outcome"],
                         "verification_status": original["verification_status"],
                         "deviations": original["deviations"]}]
        observations += [{"source": r["replication_id"], "outcome": r["observed_outcome"],
                          "verification_status": r["verification_status"], "deviations": r["deviations"],
                          "assessment": r["assessment"]} for r in replications]
        predictions = []
        for ref in experiment["prediction_refs"]:
            compatible = [o["outcome"] in ref["predicted_outcomes"] for o in observations]
            predictions.append({
                "theory_id": ref["theory_id"], "revision": ref["revision"],
                "prediction_id": ref["prediction_id"], "prediction_digest": ref["digest"],
                "declared_predicted_outcomes": ref["predicted_outcomes"],
                "observations_compatible": compatible,
                "assessment": "PREDICTION_MISMATCH_REQUIRES_REVIEW" if not all(compatible)
                              else "PREDICTIVE_COMPATIBILITY_ON_RECORDED_OUTCOMES",
            })
        evidence_gate = all(o["verification_status"] == "VERIFIED" and not o["deviations"]
                            for o in observations)
        record = {
            "schema": "imia.theory-adjudication-proposal/1.0",
            "proposal_id": _req(proposal_id, "proposal_id"),
            "experiment_id": experiment_id, "experiment_digest": experiment["digest"],
            "outcome_id": outcome_id, "outcome_digest": original["digest"],
            "replication_refs": [{"replication_id": r["replication_id"], "digest": r["digest"],
                                  "assessment": r["assessment"]} for r in replications],
            "observations": observations, "theory_assessments": predictions,
            "evidence_gate": "ELIGIBLE_FOR_HUMAN_REVIEW" if evidence_gate
                             else "REVIEW_LIMITED_UNVERIFIED_OR_DEVIATING_EVIDENCE",
            "rationale": _req(rationale, "rationale"), "proposed_by": _req(proposed_by, "proposed_by"),
            "proposed_at": _time(proposed_at, "proposed_at"), "status": "PROPOSED_NOT_ADJUDICATED",
            "permitted_decisions": sorted(DECISIONS),
            "limitations": ["Prediction compatibility is not proof of a theory.",
                            "A mismatch flags review; it does not automatically reject a theory.",
                            "No M43 theory record, M41 claim, or TECT-X state is mutated.",
                            "Evidence and identity attestations are not externally authenticated."],
        }
        payload = _json(record)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        with self.db:
            if self.db.execute("SELECT 1 FROM proposals WHERE proposal_id=?",
                               (record["proposal_id"],)).fetchone():
                raise ExperimentalResultVerificationError("proposal_id already exists")
            self.db.execute("INSERT INTO proposals VALUES(?,?,?)",
                            (record["proposal_id"], payload, digest))
            self._event({"type": "THEORY_ADJUDICATION_PROPOSED",
                         "proposal_id": record["proposal_id"], "digest": digest})
        return {**record, "digest": digest}

    def adjudicate(self, *, proposal_id, expected_proposal_digest, adjudication_id,
                   decision, reviewers, authority, rationale, adjudicated_at):
        proposal, digest = self._get("proposals", "proposal_id", proposal_id)
        if _sha(expected_proposal_digest, "expected_proposal_digest") != digest:
            raise ExperimentalResultVerificationError("stale or mismatched proposal digest")
        if decision not in DECISIONS:
            raise ExperimentalResultVerificationError("unsupported theory adjudication decision")
        if not isinstance(reviewers, list) or len(reviewers) < 2:
            raise ExperimentalResultVerificationError("two reviewer attestations required")
        normalized, reviewer_ids = [], set()
        for reviewer in reviewers:
            if not isinstance(reviewer, dict):
                raise ExperimentalResultVerificationError("reviewer attestation must be an object")
            rid = _req(reviewer.get("reviewer_id"), "reviewer_id")
            if rid in reviewer_ids:
                raise ExperimentalResultVerificationError("reviewers must be distinct")
            reviewer_ids.add(rid)
            if reviewer.get("decision") != decision or reviewer.get("proposal_digest") != digest:
                raise ExperimentalResultVerificationError("reviewers must agree on exact decision and digest")
            conflict = _req(reviewer.get("conflict_declaration"), "conflict_declaration")
            if conflict != "NONE_DECLARED" and not conflict.startswith("DISCLOSED:"):
                raise ExperimentalResultVerificationError("explicit conflict declaration required")
            normalized.append({
                "reviewer_id": rid, "role": _req(reviewer.get("role"), "reviewer role"),
                "qualifications": _req(reviewer.get("qualifications"), "reviewer qualifications"),
                "rationale": _req(reviewer.get("rationale"), "reviewer rationale"),
                "conflict_declaration": conflict, "decision": decision, "proposal_digest": digest,
                "attested_at": _time(reviewer.get("attested_at"), "reviewer attested_at"),
                "attestation": _req(reviewer.get("attestation"), "reviewer attestation"),
            })
        if not isinstance(authority, dict):
            raise ExperimentalResultVerificationError("separate authority attestation required")
        authority_id = _req(authority.get("authority_id"), "authority_id")
        if authority_id in reviewer_ids:
            raise ExperimentalResultVerificationError("adjudication authority must be separate from reviewers")
        if authority.get("decision") != decision or authority.get("proposal_digest") != digest:
            raise ExperimentalResultVerificationError("authority must affirm exact decision and digest")
        authority_record = {
            "authority_id": authority_id, "role": _req(authority.get("role"), "authority role"),
            "rationale": _req(authority.get("rationale"), "authority rationale"),
            "decision": decision, "proposal_digest": digest,
            "authorized_at": _time(authority.get("authorized_at"), "authority authorized_at"),
            "attestation": _req(authority.get("attestation"), "authority attestation"),
        }
        record = {
            "schema": "imia.theory-adjudication/1.0",
            "adjudication_id": _req(adjudication_id, "adjudication_id"),
            "proposal_id": proposal_id, "proposal_digest": digest,
            "decision": decision, "reviewers": normalized, "authority": authority_record,
            "rationale": _req(rationale, "rationale"),
            "adjudicated_at": _time(adjudicated_at, "adjudicated_at"),
            "status": "HUMAN_ADJUDICATION_RECORDED_NO_UPSTREAM_MUTATION",
        }
        payload = _json(record)
        record_digest = hashlib.sha256(payload.encode()).hexdigest()
        with self.db:
            if self.db.execute("SELECT 1 FROM adjudications WHERE adjudication_id=?",
                               (record["adjudication_id"],)).fetchone():
                raise ExperimentalResultVerificationError("adjudication_id already exists")
            self.db.execute("INSERT INTO adjudications VALUES(?,?,?)",
                            (record["adjudication_id"], payload, record_digest))
            self._event({"type": "THEORY_ADJUDICATION_RECORDED",
                         "adjudication_id": record["adjudication_id"], "digest": record_digest,
                         "proposal_digest": digest, "decision": decision})
        return {**record, "digest": record_digest}

    def get_replication(self, replication_id):
        r, d = self._get("replications", "replication_id", replication_id)
        return {**r, "digest": d}

    def get_proposal(self, proposal_id):
        r, d = self._get("proposals", "proposal_id", proposal_id)
        return {**r, "digest": d}

    def get_adjudication(self, adjudication_id):
        r, d = self._get("adjudications", "adjudication_id", adjudication_id)
        return {**r, "digest": d}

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
