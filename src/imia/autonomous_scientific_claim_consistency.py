"""M42: evidence-bound cross-claim consistency and conflict adjudication.

Conflict candidates are recorded as reviewable assertions. This module does not
infer logical contradiction from text similarity or declare scientific claims false.
"""
import hashlib
import json
import re
import sqlite3
import uuid
from collections import deque
from datetime import datetime, timezone

HEX64 = re.compile(r"^[0-9a-f]{64}$")
GENESIS = "0" * 64
CONFLICT_TYPES = {"DIRECT_CONTRADICTION", "SCOPE_OVERLAP", "CONDITIONAL_CONFLICT",
                  "QUANTITY_INCOMPATIBILITY", "METHODOLOGICAL_DISAGREEMENT",
                  "THEORY_LEVEL_INCOMPATIBILITY"}
RESOLUTIONS = {"NO_CONFLICT", "COEXIST_WITH_SCOPE", "CONFIRM_CONFLICT",
               "ESCALATE_FOR_FORMAL_REVIEW"}


class ClaimConsistencyError(ValueError):
    """Invalid claim, conflict candidate, or adjudication."""


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise ClaimConsistencyError("record must be finite JSON-compatible data")


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ClaimConsistencyError(field + " must be non-empty text")
    return value.strip()


def _time(value, field):
    _text(value, field)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ClaimConsistencyError(field + " must be timezone-aware ISO-8601")
    if parsed.tzinfo is None:
        raise ClaimConsistencyError(field + " must include timezone")
    return parsed.astimezone(timezone.utc).isoformat()


class AutonomousScientificClaimConsistency:
    """Append-only conflict register with explicit dependency impact analysis."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS claims (
          claim_id TEXT PRIMARY KEY, claim_json TEXT NOT NULL, claim_digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS conflicts (
          conflict_id TEXT PRIMARY KEY, conflict_json TEXT NOT NULL,
          conflict_digest TEXT NOT NULL, previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS conflict_heads (
          conflict_id TEXT PRIMARY KEY, status TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS conflict_events (
          seq INTEGER PRIMARY KEY AUTOINCREMENT, event_json TEXT NOT NULL,
          previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS conflicts_no_update BEFORE UPDATE ON conflicts
          BEGIN SELECT RAISE(ABORT, 'conflict history is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS conflicts_no_delete BEFORE DELETE ON conflicts
          BEGIN SELECT RAISE(ABORT, 'conflict history is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS conflict_events_no_update BEFORE UPDATE ON conflict_events
          BEGIN SELECT RAISE(ABORT, 'event history is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS conflict_events_no_delete BEFORE DELETE ON conflict_events
          BEGIN SELECT RAISE(ABORT, 'event history is append-only'); END;
        """)
        self.db.commit()

    def register_supported_claim(self, claim):
        if not isinstance(claim, dict) or claim.get("schema") != "imia.supported-scientific-claim/1.0":
            raise ClaimConsistencyError("M41 supported scientific claim record required")
        if claim.get("status") != "SUPPORTED":
            raise ClaimConsistencyError("only currently SUPPORTED claims can be registered")
        cid = _text(claim.get("claim_id"), "claim_id")
        _text(claim.get("proposition"), "proposition")
        _time(claim.get("accepted_at"), "accepted_at")
        deps = claim.get("dependencies", [])
        if not isinstance(deps, list) or any(not isinstance(x, str) or not x.strip() for x in deps):
            raise ClaimConsistencyError("dependencies must be claim IDs")
        digest = hashlib.sha256(_canonical(claim).encode()).hexdigest()
        with self.db:
            existing = self.db.execute("SELECT claim_digest FROM claims WHERE claim_id=?", (cid,)).fetchone()
            if existing and existing[0] != digest:
                raise ClaimConsistencyError("claim ID already registered with a different revision")
            self.db.execute("INSERT OR IGNORE INTO claims VALUES(?,?,?)", (cid, _canonical(claim), digest))
        return {"claim_id": cid, "claim_digest": digest, "registered": True}

    def _claim(self, cid):
        row = self.db.execute("SELECT claim_json,claim_digest FROM claims WHERE claim_id=?", (cid,)).fetchone()
        if not row:
            raise ClaimConsistencyError("claim is not registered: " + cid)
        return json.loads(row[0]), row[1]

    def _dependents(self, roots):
        rows = self.db.execute("SELECT claim_id,claim_json FROM claims").fetchall()
        deps = {cid: set(json.loads(raw).get("dependencies", [])) for cid, raw in rows}
        found, queue = set(), deque(roots)
        while queue:
            parent = queue.popleft()
            for child, parents in deps.items():
                if child not in roots and child not in found and parent in parents:
                    found.add(child)
                    queue.append(child)
        return sorted(found)

    def _append_event(self, event):
        payload = _canonical(event)
        row = self.db.execute("SELECT record_hash FROM conflict_events ORDER BY seq DESC LIMIT 1").fetchone()
        previous = row[0] if row else GENESIS
        digest = hashlib.sha256((previous + payload).encode()).hexdigest()
        self.db.execute("INSERT INTO conflict_events(event_json,previous_hash,record_hash) VALUES(?,?,?)",
                        (payload, previous, digest))
        return digest

    def submit_conflict_candidate(self, *, claim_a, claim_b, conflict_type, scope,
                                  rationale, evidence_refs, submitted_by, submitted_at,
                                  assessment="UNVERIFIED"):
        a, da = self._claim(_text(claim_a, "claim_a"))
        b, db = self._claim(_text(claim_b, "claim_b"))
        if claim_a == claim_b:
            raise ClaimConsistencyError("a claim cannot conflict with itself")
        if conflict_type not in CONFLICT_TYPES:
            raise ClaimConsistencyError("unsupported conflict type")
        if assessment not in {"UNVERIFIED", "EVIDENCE_ATTACHED"}:
            raise ClaimConsistencyError("assessment must be UNVERIFIED or EVIDENCE_ATTACHED")
        if not isinstance(evidence_refs, list) or any(not isinstance(x, str) or not x.strip() for x in evidence_refs):
            raise ClaimConsistencyError("evidence_refs must be a list of non-empty references")
        if assessment == "EVIDENCE_ATTACHED" and not evidence_refs:
            raise ClaimConsistencyError("EVIDENCE_ATTACHED requires evidence references")
        created = _time(submitted_at, "submitted_at")
        cid = uuid.uuid4().hex
        roots = sorted([claim_a, claim_b])
        affected = self._dependents(roots)
        record = {"schema":"imia.scientific-claim-conflict-candidate/1.0",
          "conflict_id":cid,"claim_ids":roots,"claim_digests":{claim_a:da,claim_b:db},
          "claim_propositions":{claim_a:a["proposition"],claim_b:b["proposition"]},
          "conflict_type":conflict_type,"scope":_text(scope,"scope"),
          "rationale":_text(rationale,"rationale"),"evidence_refs":evidence_refs,
          "assessment":assessment,"submitted_by":_text(submitted_by,"submitted_by"),
          "submitted_at":created,"status":"OPEN_FOR_REVIEW",
          "affected_dependent_claim_ids":affected,
          "governance_note":"Candidate conflict only; neither claim is rejected or modified."}
        payload = _canonical(record)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        row = self.db.execute("SELECT record_hash FROM conflicts ORDER BY rowid DESC LIMIT 1").fetchone()
        previous = row[0] if row else GENESIS
        chain = hashlib.sha256((previous + payload).encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT INTO conflicts VALUES(?,?,?,?,?)", (cid,payload,digest,previous,chain))
            self.db.execute("INSERT INTO conflict_heads VALUES(?,?)", (cid,"OPEN_FOR_REVIEW"))
            event = {"event_type":"CONFLICT_CANDIDATE_SUBMITTED","conflict_id":cid,
                     "conflict_digest":digest,"claim_ids":roots,"affected_dependents":affected,
                     "occurred_at":created}
            event["ledger_hash"] = self._append_event(event)
        return {**record,"conflict_digest":digest,"ledger_hash":event["ledger_hash"]}

    def adjudicate_conflict(self, *, conflict_id, expected_conflict_digest, resolution,
                            reviewer_decisions, authority, adjudicated_at, scope_note=None):
        conflict_id = _text(conflict_id,"conflict_id")
        row = self.db.execute("SELECT conflict_json,conflict_digest FROM conflicts WHERE conflict_id=?",
                              (conflict_id,)).fetchone()
        if not row:
            raise ClaimConsistencyError("unknown conflict")
        record, digest = json.loads(row[0]), row[1]
        if digest != expected_conflict_digest:
            raise ClaimConsistencyError("stale conflict digest")
        status = self.db.execute("SELECT status FROM conflict_heads WHERE conflict_id=?",
                                  (conflict_id,)).fetchone()[0]
        if status != "OPEN_FOR_REVIEW":
            raise ClaimConsistencyError("conflict already adjudicated")
        if resolution not in RESOLUTIONS:
            raise ClaimConsistencyError("unsupported resolution")
        when = _time(adjudicated_at,"adjudicated_at")
        if not isinstance(reviewer_decisions,list) or len(reviewer_decisions)<2:
            raise ClaimConsistencyError("at least two independent reviewer decisions required")
        reviewers=set()
        for review in reviewer_decisions:
            if not isinstance(review,dict):
                raise ClaimConsistencyError("reviewer decision must be an object")
            rid=_text(review.get("reviewer_id"),"reviewer_id")
            if rid in reviewers:
                raise ClaimConsistencyError("reviewers must be distinct")
            reviewers.add(rid)
            if review.get("conflict_digest") != digest or review.get("resolution") != resolution:
                raise ClaimConsistencyError("reviewers must agree on the exact conflict digest and resolution")
            _text(review.get("rationale"),"review rationale")
            _text(review.get("attestation"),"review attestation")
            _time(review.get("reviewed_at"),"reviewed_at")
        if not isinstance(authority,dict) or authority.get("authorized") is not True:
            raise ClaimConsistencyError("separate authorized adjudication authority required")
        aid=_text(authority.get("authority_id"),"authority_id")
        if aid in reviewers or authority.get("conflict_digest") != digest or authority.get("resolution") != resolution:
            raise ClaimConsistencyError("authority must be separate and attest to the same digest and resolution")
        _text(authority.get("authorization_basis"),"authorization_basis")
        _text(authority.get("attestation"),"authority attestation")
        _time(authority.get("approved_at"),"approved_at")
        note = _text(scope_note,"scope_note") if scope_note is not None else None
        new_status = {"NO_CONFLICT":"CLOSED_NO_CONFLICT","COEXIST_WITH_SCOPE":"CLOSED_SCOPED",
                      "CONFIRM_CONFLICT":"CONFIRMED_CONFLICT_REQUIRES_CLAIM_REVALIDATION",
                      "ESCALATE_FOR_FORMAL_REVIEW":"ESCALATED"}[resolution]
        event={"event_type":"CONFLICT_ADJUDICATED","conflict_id":conflict_id,
          "conflict_digest":digest,"resolution":resolution,"status":new_status,
          "reviewer_ids":sorted(reviewers),"authority_id":aid,"scope_note":note,
          "adjudicated_at":when,"claim_ids":record["claim_ids"],
          "claim_mutation":False,
          "limitations":["Reviewer and authority attestations are not authenticated by this module.",
                         "A confirmed conflict requires a separate M41 claim-revalidation workflow.",
                         "The module does not prove logical inconsistency or scientific falsity."]}
        with self.db:
            self.db.execute("UPDATE conflict_heads SET status=? WHERE conflict_id=?",(new_status,conflict_id))
            event["ledger_hash"]=self._append_event(event)
        return event

    def get_conflict(self, conflict_id):
        row=self.db.execute("SELECT conflict_json,conflict_digest FROM conflicts WHERE conflict_id=?",
                            (conflict_id,)).fetchone()
        if not row: raise ClaimConsistencyError("unknown conflict")
        status=self.db.execute("SELECT status FROM conflict_heads WHERE conflict_id=?",(conflict_id,)).fetchone()[0]
        return {**json.loads(row[0]),"conflict_digest":row[1],"current_status":status}

    def verify_event_ledger(self):
        previous=GENESIS
        for payload,stored_prev,stored_hash in self.db.execute(
            "SELECT event_json,previous_hash,record_hash FROM conflict_events ORDER BY seq"):
            if stored_prev != previous or hashlib.sha256((previous+payload).encode()).hexdigest()!=stored_hash:
                return {"valid":False}
            previous=stored_hash
        return {"valid":True,"event_count":self.db.execute("SELECT COUNT(*) FROM conflict_events").fetchone()[0],
                "final_hash":previous}

    def close(self):
        self.db.close()
