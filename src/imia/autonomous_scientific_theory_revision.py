"""M43: evidence-driven theory comparison and controlled revision proposals.

This engine records supplied, provenance-bound assessments. It does not execute
scientific models, authenticate external evidence, or declare a theory true.
"""
import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone

HEX64 = re.compile(r"^[0-9a-f]{64}$")
GENESIS = "0" * 64
OUTCOMES = {"RETAIN", "REVISE", "SUSPEND_FOR_REVIEW", "INCOMPARABLE"}


class TheoryRevisionError(ValueError):
    """Invalid theory, evidence, evaluation, or revision proposal."""


def _json(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise TheoryRevisionError("records must be finite JSON-compatible values")


def _required(value, field):
    if not isinstance(value, str) or not value.strip():
        raise TheoryRevisionError(field + " must be non-empty text")
    return value.strip()


def _timestamp(value, field):
    _required(value, field)
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise TheoryRevisionError(field + " must be timezone-aware ISO-8601")
    if dt.tzinfo is None:
        raise TheoryRevisionError(field + " must include timezone")
    return dt.astimezone(timezone.utc).isoformat()


def _digest(value, field):
    if not isinstance(value, str) or not HEX64.fullmatch(value):
        raise TheoryRevisionError(field + " must be a lowercase SHA-256 digest")
    return value


class AutonomousScientificTheoryRevision:
    """Append-only theory/evidence register with non-automatic model selection."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS theories(
          theory_id TEXT NOT NULL, revision TEXT NOT NULL, payload TEXT NOT NULL,
          digest TEXT NOT NULL, PRIMARY KEY(theory_id, revision));
        CREATE TABLE IF NOT EXISTS evidence(
          evidence_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS evaluations(
          evaluation_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS proposals(
          proposal_id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL,
          previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS theories_no_update BEFORE UPDATE ON theories
          BEGIN SELECT RAISE(ABORT, 'theory revisions are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS theories_no_delete BEFORE DELETE ON theories
          BEGIN SELECT RAISE(ABORT, 'theory revisions are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS evidence_no_update BEFORE UPDATE ON evidence
          BEGIN SELECT RAISE(ABORT, 'evidence records are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS evidence_no_delete BEFORE DELETE ON evidence
          BEGIN SELECT RAISE(ABORT, 'evidence records are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS evaluations_no_update BEFORE UPDATE ON evaluations
          BEGIN SELECT RAISE(ABORT, 'evaluations are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS evaluations_no_delete BEFORE DELETE ON evaluations
          BEGIN SELECT RAISE(ABORT, 'evaluations are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS proposals_no_update BEFORE UPDATE ON proposals
          BEGIN SELECT RAISE(ABORT, 'revision proposals are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS proposals_no_delete BEFORE DELETE ON proposals
          BEGIN SELECT RAISE(ABORT, 'revision proposals are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON events
          BEGIN SELECT RAISE(ABORT, 'event history is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON events
          BEGIN SELECT RAISE(ABORT, 'event history is append-only'); END;
        """)
        self.db.commit()

    def _event(self, event):
        payload = _json(event)
        row = self.db.execute("SELECT record_hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        previous = row[0] if row else GENESIS
        digest = hashlib.sha256((previous + payload).encode()).hexdigest()
        self.db.execute("INSERT INTO events(payload,previous_hash,record_hash) VALUES(?,?,?)",
                        (payload, previous, digest))
        return digest

    def _get(self, table, key_col, key):
        row = self.db.execute("SELECT payload,digest FROM " + table + " WHERE " + key_col + "=?",
                              (key,)).fetchone()
        if not row:
            raise TheoryRevisionError("unknown " + key_col + ": " + key)
        return json.loads(row[0]), row[1]

    def register_theory(self, theory):
        if not isinstance(theory, dict) or theory.get("schema") != "imia.scientific-theory/1.0":
            raise TheoryRevisionError("scientific-theory/1.0 record required")
        tid = _required(theory.get("theory_id"), "theory_id")
        rev = _required(theory.get("revision"), "revision")
        _required(theory.get("name"), "name")
        _required(theory.get("description"), "description")
        _timestamp(theory.get("created_at"), "created_at")
        if not isinstance(theory.get("explanatory_claim_ids"), list):
            raise TheoryRevisionError("explanatory_claim_ids must be a list")
        if not isinstance(theory.get("assumptions", []), list):
            raise TheoryRevisionError("assumptions must be a list")
        payload = _json(theory)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        old = self.db.execute("SELECT digest FROM theories WHERE theory_id=? AND revision=?",
                              (tid, rev)).fetchone()
        if old and old[0] != digest:
            raise TheoryRevisionError("theory revision already exists with different content")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO theories VALUES(?,?,?,?)", (tid, rev, payload, digest))
            self._event({"type":"THEORY_REVISION_REGISTERED","theory_id":tid,
                         "revision":rev,"digest":digest})
        return {"theory_id":tid,"revision":rev,"digest":digest,"registered":True}

    def register_evidence(self, evidence):
        if not isinstance(evidence, dict) or evidence.get("schema") != "imia.verified-evidence/1.0":
            raise TheoryRevisionError("verified-evidence/1.0 record required")
        eid = _required(evidence.get("evidence_id"), "evidence_id")
        _required(evidence.get("source_ref"), "source_ref")
        _required(evidence.get("provenance"), "provenance")
        _timestamp(evidence.get("observed_at"), "observed_at")
        _timestamp(evidence.get("recorded_at"), "recorded_at")
        if evidence.get("verification_status") not in {"VERIFIED", "UNVERIFIED", "DISPUTED"}:
            raise TheoryRevisionError("unsupported verification_status")
        if not isinstance(evidence.get("supports_claim_ids", []), list):
            raise TheoryRevisionError("supports_claim_ids must be a list")
        payload = _json(evidence)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        old = self.db.execute("SELECT digest FROM evidence WHERE evidence_id=?", (eid,)).fetchone()
        if old and old[0] != digest:
            raise TheoryRevisionError("evidence ID already exists with different content")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO evidence VALUES(?,?,?)", (eid,payload,digest))
            self._event({"type":"EVIDENCE_REGISTERED","evidence_id":eid,"digest":digest,
                         "verification_status":evidence["verification_status"]})
        return {"evidence_id":eid,"digest":digest,"registered":True}

    def record_evaluation(self, *, theory_id, revision, evidence_ids, explanatory_coverage,
                          unresolved_conflict_ids, limitations, evaluator, evaluated_at,
                          assessment_basis):
        theory, tdigest = self._get("theories", "theory_id", theory_id) if False else (None, None)
        row = self.db.execute("SELECT payload,digest FROM theories WHERE theory_id=? AND revision=?",
                              (theory_id,revision)).fetchone()
        if not row:
            raise TheoryRevisionError("unknown theory revision")
        theory, tdigest = json.loads(row[0]), row[1]
        if not isinstance(evidence_ids,list) or not evidence_ids:
            raise TheoryRevisionError("evidence_ids must be a non-empty list")
        evidence_records = []
        for eid in evidence_ids:
            ev, ed = self._get("evidence","evidence_id",_required(eid,"evidence_id"))
            evidence_records.append({"evidence_id":eid,"digest":ed,
                                     "verification_status":ev["verification_status"]})
        if not isinstance(explanatory_coverage,dict) or not explanatory_coverage:
            raise TheoryRevisionError("explanatory_coverage must be a non-empty mapping")
        if any(not isinstance(v,bool) for v in explanatory_coverage.values()):
            raise TheoryRevisionError("coverage values must be booleans")
        if not isinstance(unresolved_conflict_ids,list) or not isinstance(limitations,list):
            raise TheoryRevisionError("conflicts and limitations must be lists")
        if not all(isinstance(x,str) and x.strip() for x in unresolved_conflict_ids+limitations):
            raise TheoryRevisionError("conflict IDs and limitations must be non-empty strings")
        record = {"schema":"imia.theory-evaluation/1.0","evaluation_id":uuid.uuid4().hex,
          "theory_id":theory_id,"revision":revision,"theory_digest":tdigest,
          "evidence":evidence_records,"explanatory_coverage":explanatory_coverage,
          "unresolved_conflict_ids":sorted(set(unresolved_conflict_ids)),
          "limitations":limitations,"evaluator":_required(evaluator,"evaluator"),
          "evaluated_at":_timestamp(evaluated_at,"evaluated_at"),
          "assessment_basis":_required(assessment_basis,"assessment_basis"),
          "coverage_semantics":"Caller-supplied mapping; not independently inferred or validated."}
        payload=_json(record); digest=hashlib.sha256(payload.encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT INTO evaluations VALUES(?,?,?)",(record["evaluation_id"],payload,digest))
            self._event({"type":"THEORY_EVALUATED","evaluation_id":record["evaluation_id"],
                         "digest":digest,"theory_digest":tdigest})
        return {**record,"digest":digest}

    def compare_theories(self, evaluation_ids):
        if not isinstance(evaluation_ids,list) or len(evaluation_ids)<2 or len(set(evaluation_ids))!=len(evaluation_ids):
            raise TheoryRevisionError("at least two distinct evaluation IDs required")
        rows=[]
        for eid in evaluation_ids:
            rec,digest=self._get("evaluations","evaluation_id",_required(eid,"evaluation_id"))
            verified=[e for e in rec["evidence"] if e["verification_status"]=="VERIFIED"]
            unverified=[e for e in rec["evidence"] if e["verification_status"]!="VERIFIED"]
            rows.append({"evaluation_id":eid,"evaluation_digest":digest,
              "theory_id":rec["theory_id"],"revision":rec["revision"],
              "verified_evidence_count":len(verified),"unverified_or_disputed_evidence_count":len(unverified),
              "coverage_count":sum(rec["explanatory_coverage"].values()),
              "coverage_total":len(rec["explanatory_coverage"]),
              "unresolved_conflicts":rec["unresolved_conflict_ids"],
              "limitations":rec["limitations"]})
        # No scalar winner: evidence sufficiency and unresolved conflicts are explicit gates.
        admissible=[r for r in rows if r["verified_evidence_count"]>0 and
                    r["unverified_or_disputed_evidence_count"]==0 and not r["limitations"]]
        return {"schema":"imia.theory-comparison/1.0","evaluations":rows,
          "admissible_evaluation_ids":[r["evaluation_id"] for r in admissible],
          "selection":"NO_AUTOMATIC_WINNER",
          "decision_rule":"Review verified evidence, coverage semantics, unresolved conflicts, scope and limitations; do not select by a generated scalar score.",
          "limitations":["Evidence verification labels and coverage are caller-supplied, not authenticated here.",
                         "Comparisons are descriptive and do not establish explanatory superiority or truth."]}

    def propose_revision(self, *, theory_id, from_revision, proposed_revision,
                         source_evaluation_ids, change_description, rationale,
                         evidence_ids, affected_claim_ids, conflict_ids, proposer, proposed_at):
        source_row=self.db.execute("SELECT payload,digest FROM theories WHERE theory_id=? AND revision=?",
                                   (theory_id,from_revision)).fetchone()
        if not source_row: raise TheoryRevisionError("source theory revision is not registered")
        if self.db.execute("SELECT 1 FROM theories WHERE theory_id=? AND revision=?",
                           (theory_id,proposed_revision)).fetchone():
            raise TheoryRevisionError("proposed revision already exists")
        if not isinstance(source_evaluation_ids,list) or not source_evaluation_ids:
            raise TheoryRevisionError("source_evaluation_ids required")
        evals=[]
        for eid in source_evaluation_ids:
            ev,ed=self._get("evaluations","evaluation_id",_required(eid,"evaluation_id"))
            if ev["theory_id"]!=theory_id or ev["revision"]!=from_revision:
                raise TheoryRevisionError("source evaluations must assess the exact source theory revision")
            evals.append({"evaluation_id":eid,"digest":ed})
        if not isinstance(evidence_ids,list) or not evidence_ids:
            raise TheoryRevisionError("revision evidence_ids required")
        evid=[]
        for eid in evidence_ids:
            _,ed=self._get("evidence","evidence_id",_required(eid,"evidence_id"))
            evid.append({"evidence_id":eid,"digest":ed})
        for name,items in (("affected_claim_ids",affected_claim_ids),("conflict_ids",conflict_ids)):
            if not isinstance(items,list) or any(not isinstance(x,str) or not x.strip() for x in items):
                raise TheoryRevisionError(name+" must be a list of non-empty identifiers")
        proposal={"schema":"imia.theory-revision-proposal/1.0","proposal_id":uuid.uuid4().hex,
          "theory_id":theory_id,"from_revision":from_revision,"proposed_revision":_required(proposed_revision,"proposed_revision"),
          "source_theory_digest":source_row[1],"source_evaluations":evals,"evidence":evid,
          "change_description":_required(change_description,"change_description"),
          "rationale":_required(rationale,"rationale"),"affected_claim_ids":sorted(set(affected_claim_ids)),
          "conflict_ids":sorted(set(conflict_ids)),"proposer":_required(proposer,"proposer"),
          "proposed_at":_timestamp(proposed_at,"proposed_at"),
          "status":"PROPOSED_NOT_ADOPTED","adoption_authorized":False,
          "governance_note":"Proposal only. Does not replace the source theory, alter claim status, or resolve conflicts."}
        payload=_json(proposal); digest=hashlib.sha256(payload.encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT INTO proposals VALUES(?,?,?)",(proposal["proposal_id"],payload,digest))
            self._event({"type":"THEORY_REVISION_PROPOSED","proposal_id":proposal["proposal_id"],
                         "digest":digest,"source_theory_digest":source_row[1]})
        return {**proposal,"digest":digest}

    def get_proposal(self, proposal_id):
        record,digest=self._get("proposals","proposal_id",proposal_id)
        return {**record,"digest":digest}

    def verify_event_ledger(self):
        previous=GENESIS
        for payload,stored_prev,stored_hash in self.db.execute(
            "SELECT payload,previous_hash,record_hash FROM events ORDER BY seq"):
            if stored_prev!=previous or hashlib.sha256((previous+payload).encode()).hexdigest()!=stored_hash:
                return {"valid":False}
            previous=stored_hash
        return {"valid":True,"event_count":self.db.execute("SELECT COUNT(*) FROM events").fetchone()[0],
                "final_hash":previous}

    def close(self):
        self.db.close()
