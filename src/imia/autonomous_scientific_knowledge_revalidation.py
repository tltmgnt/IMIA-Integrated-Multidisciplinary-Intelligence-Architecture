"""Temporal revalidation and explicit dependency invalidation for supported claims (M41).

New evidence opens review; it never silently rewrites or automatically rejects a claim.
Attestations and source digests are recorded, not externally authenticated here.
"""
import hashlib
import json
import re
import sqlite3
import uuid
from collections import deque
from datetime import datetime, timezone

GENESIS = "0" * 64
HEX64 = re.compile(r"^[0-9a-f]{64}$")
EVENTS = {"CONTRADICTS", "INVALIDATES", "EXPIRES", "UPDATES", "REAFFIRMS"}
RESOLUTIONS = {"REAFFIRM", "SUPERSEDE", "WITHDRAW"}


class KnowledgeRevalidationError(ValueError):
    """Invalid claim, evidence event, or revalidation decision."""


def _json(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise KnowledgeRevalidationError("value must be finite JSON-compatible data")


def _digest(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise KnowledgeRevalidationError(name + " must be non-empty text")
    return value.strip()


def _timestamp(value, name):
    if not isinstance(value, str):
        raise KnowledgeRevalidationError(name + " must be timezone-aware ISO-8601")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise KnowledgeRevalidationError(name + " must be timezone-aware ISO-8601")
    if dt.tzinfo is None:
        raise KnowledgeRevalidationError(name + " must include a timezone")
    return dt.astimezone(timezone.utc).isoformat()


class AutonomousScientificKnowledgeRevalidator:
    """Append-only claim history with explicit dependency-based review propagation."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS claims (
          claim_id TEXT NOT NULL, revision INTEGER NOT NULL, claim_json TEXT NOT NULL,
          claim_digest TEXT NOT NULL, previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL,
          created_at TEXT NOT NULL, PRIMARY KEY(claim_id, revision));
        CREATE TABLE IF NOT EXISTS claim_heads (
          claim_id TEXT PRIMARY KEY, revision INTEGER NOT NULL, status TEXT NOT NULL,
          FOREIGN KEY(claim_id,revision) REFERENCES claims(claim_id,revision));
        CREATE TABLE IF NOT EXISTS revalidation_events (
          seq INTEGER PRIMARY KEY AUTOINCREMENT, event_json TEXT NOT NULL,
          previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS claims_no_update BEFORE UPDATE ON claims
          BEGIN SELECT RAISE(ABORT, 'claim history is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS claims_no_delete BEFORE DELETE ON claims
          BEGIN SELECT RAISE(ABORT, 'claim history is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON revalidation_events
          BEGIN SELECT RAISE(ABORT, 'event history is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON revalidation_events
          BEGIN SELECT RAISE(ABORT, 'event history is append-only'); END;
        """)
        self.db.commit()

    @staticmethod
    def validate_adjudication(record):
        if not isinstance(record, dict) or record.get("schema") != "imia.autonomous-scientific-result-adjudication/1.0":
            raise KnowledgeRevalidationError("M40 adjudication record required")
        if record.get("decision") != "SUPPORT":
            raise KnowledgeRevalidationError("only M40 SUPPORT decisions can register supported claims")
        transition = record.get("tect_x_transition")
        if not isinstance(transition, dict) or transition.get("to") != "SUPPORTED" or transition.get("authorized") is not True:
            raise KnowledgeRevalidationError("M40 must authorize the SUPPORTED transition")
        upstream = record.get("upstream")
        if not isinstance(upstream, dict):
            raise KnowledgeRevalidationError("M40 upstream evidence binding required")
        for key in ("m39_report_id", "m38_execution_report_id"):
            _required(upstream.get(key), key)
        for key in ("m39_package_digest", "m38_execution_report_digest"):
            if not isinstance(upstream.get(key), str) or not HEX64.fullmatch(upstream[key]):
                raise KnowledgeRevalidationError(key + " must be a SHA-256 digest")
        return _digest(record)

    def _append_event(self, event):
        payload = _json(event)
        row = self.db.execute("SELECT record_hash FROM revalidation_events ORDER BY seq DESC LIMIT 1").fetchone()
        previous = row[0] if row else GENESIS
        record_hash = hashlib.sha256((previous + payload).encode()).hexdigest()
        self.db.execute("INSERT INTO revalidation_events(event_json,previous_hash,record_hash) VALUES(?,?,?)",
                        (payload, previous, record_hash))
        return record_hash

    def _head(self, claim_id):
        row = self.db.execute("""SELECT h.revision,h.status,c.claim_json,c.claim_digest
            FROM claim_heads h JOIN claims c ON c.claim_id=h.claim_id AND c.revision=h.revision
            WHERE h.claim_id=?""", (claim_id,)).fetchone()
        if not row:
            raise KnowledgeRevalidationError("unknown claim: " + claim_id)
        return {"revision": row[0], "status": row[1], "record": json.loads(row[2]), "digest": row[3]}

    def register_supported_claim(self, *, m40_adjudication, claim_id, proposition,
                                 dependencies=None, accepted_at):
        adjudication_digest = self.validate_adjudication(m40_adjudication)
        claim_id = _required(claim_id, "claim_id")
        proposition = _required(proposition, "proposition")
        accepted_at = _timestamp(accepted_at, "accepted_at")
        dependencies = [] if dependencies is None else dependencies
        if not isinstance(dependencies, list) or any(not isinstance(x, str) or not x.strip() for x in dependencies):
            raise KnowledgeRevalidationError("dependencies must be a list of claim IDs")
        dependencies = sorted(set(x.strip() for x in dependencies))
        if claim_id in dependencies:
            raise KnowledgeRevalidationError("claim cannot depend on itself")
        with self.db:
            if self.db.execute("SELECT 1 FROM claim_heads WHERE claim_id=?", (claim_id,)).fetchone():
                raise KnowledgeRevalidationError("claim already registered; revisions must use revalidation")
            for dep in dependencies:
                self._head(dep)
            record = {"schema": "imia.supported-scientific-claim/1.0", "claim_id": claim_id,
                      "revision": 1, "proposition": proposition, "dependencies": dependencies,
                      "status": "SUPPORTED", "accepted_at": accepted_at,
                      "m40_adjudication_id": _required(m40_adjudication.get("adjudication_id"), "adjudication_id"),
                      "m40_adjudication_digest": adjudication_digest,
                      "m39_report_id": m40_adjudication["upstream"]["m39_report_id"],
                      "m39_package_digest": m40_adjudication["upstream"]["m39_package_digest"],
                      "m38_execution_report_id": m40_adjudication["upstream"]["m38_execution_report_id"],
                      "m38_execution_report_digest": m40_adjudication["upstream"]["m38_execution_report_digest"]}
            self._insert_claim(record)
            return record

    def _insert_claim(self, record):
        payload = _json(record)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        prior = self.db.execute("SELECT record_hash FROM claims WHERE claim_id=? ORDER BY revision DESC LIMIT 1",
                                (record["claim_id"],)).fetchone()
        previous = prior[0] if prior else GENESIS
        chain = hashlib.sha256((previous + payload).encode()).hexdigest()
        self.db.execute("INSERT INTO claims VALUES(?,?,?,?,?,?,?)",
                        (record["claim_id"], record["revision"], payload, digest, previous, chain, record["created_at"] if "created_at" in record else record.get("accepted_at", record.get("reviewed_at"))))
        self.db.execute("""INSERT INTO claim_heads VALUES(?,?,?)
            ON CONFLICT(claim_id) DO UPDATE SET revision=excluded.revision,status=excluded.status""",
                        (record["claim_id"], record["revision"], record["status"]))
        return digest

    def _dependents(self, root):
        rows = self.db.execute("SELECT claim_id,claim_json FROM claim_heads h JOIN claims c USING(claim_id,revision)").fetchall()
        deps = {cid: json.loads(raw).get("dependencies", []) for cid, raw in rows}
        found, queue = set(), deque([root])
        while queue:
            parent = queue.popleft()
            for child, declared in deps.items():
                if child != root and child not in found and parent in declared:
                    found.add(child)
                    queue.append(child)
        return sorted(found)

    def submit_evidence_event(self, *, claim_id, evidence_id, evidence_digest, source_ref,
                              event_type, verification_status, provenance, occurred_at,
                              reviewer_id=None, verification_attestation=None):
        claim_id = _required(claim_id, "claim_id")
        evidence_id = _required(evidence_id, "evidence_id")
        source_ref = _required(source_ref, "source_ref")
        provenance = _required(provenance, "provenance")
        occurred_at = _timestamp(occurred_at, "occurred_at")
        if event_type not in EVENTS:
            raise KnowledgeRevalidationError("unsupported evidence event type")
        if not isinstance(evidence_digest, str) or not HEX64.fullmatch(evidence_digest):
            raise KnowledgeRevalidationError("evidence_digest must be SHA-256")
        if verification_status not in {"UNVERIFIED", "VERIFIED_BY_AUTHORITY"}:
            raise KnowledgeRevalidationError("verification_status must be explicit")
        if verification_status == "VERIFIED_BY_AUTHORITY":
            _required(reviewer_id, "reviewer_id")
            _required(verification_attestation, "verification_attestation")
        with self.db:
            head = self._head(claim_id)
            if head["status"] not in {"SUPPORTED", "REVALIDATION_REQUIRED", "DEPENDENCY_REVALIDATION_REQUIRED"}:
                raise KnowledgeRevalidationError("claim is not eligible for new evidence review")
            direct_status = "REVALIDATION_REQUIRED" if verification_status == "VERIFIED_BY_AUTHORITY" else "REVIEW_REQUIRED_UNVERIFIED_EVIDENCE"
            self.db.execute("UPDATE claim_heads SET status=? WHERE claim_id=?", (direct_status, claim_id))
            affected = self._dependents(claim_id)
            for dependent in affected:
                current = self._head(dependent)
                if current["status"] == "SUPPORTED":
                    self.db.execute("UPDATE claim_heads SET status='DEPENDENCY_REVALIDATION_REQUIRED' WHERE claim_id=?", (dependent,))
            event = {"schema": "imia.scientific-knowledge-revalidation-event/1.0",
                     "event_id": uuid.uuid4().hex, "claim_id": claim_id,
                     "claim_revision": head["revision"], "claim_digest": head["digest"],
                     "evidence_id": evidence_id, "evidence_digest": evidence_digest,
                     "source_ref": source_ref, "provenance": provenance, "event_type": event_type,
                     "verification_status": verification_status, "reviewer_id": reviewer_id,
                     "verification_attestation": verification_attestation,
                     "occurred_at": occurred_at, "new_claim_acceptance": False,
                     "dependent_claims_flagged": affected,
                     "decision": "REVALIDATION_REQUIRED" if verification_status == "VERIFIED_BY_AUTHORITY" else "UNVERIFIED_EVIDENCE_RECORDED_ONLY",
                     "limitations": ["Evidence bytes and source authenticity are not fetched or independently verified by this module.",
                                     "Verification is an external reviewer attestation.",
                                     "Dependency propagation follows only explicitly declared claim IDs.",
                                     "A review flag does not establish that a claim is false."]}
            event["ledger_record_hash"] = self._append_event(event)
            return event

    def resolve_revalidation(self, *, claim_id, expected_claim_digest, resolution,
                             reviewer_decisions, authority, reviewed_at, replacement_proposition=None):
        claim_id = _required(claim_id, "claim_id")
        reviewed_at = _timestamp(reviewed_at, "reviewed_at")
        if resolution not in RESOLUTIONS:
            raise KnowledgeRevalidationError("resolution must be REAFFIRM, SUPERSEDE, or WITHDRAW")
        with self.db:
            head = self._head(claim_id)
            if head["status"] not in {"REVALIDATION_REQUIRED", "REVIEW_REQUIRED_UNVERIFIED_EVIDENCE",
                                      "DEPENDENCY_REVALIDATION_REQUIRED"}:
                raise KnowledgeRevalidationError("claim has no pending revalidation")
            if expected_claim_digest != head["digest"]:
                raise KnowledgeRevalidationError("stale claim digest; refresh before adjudication")
            if not isinstance(reviewer_decisions, list) or len(reviewer_decisions) < 2:
                raise KnowledgeRevalidationError("at least two reviewer decisions are required")
            ids, votes = set(), set()
            for review in reviewer_decisions:
                if not isinstance(review, dict):
                    raise KnowledgeRevalidationError("review decisions must be objects")
                rid = _required(review.get("reviewer_id"), "reviewer_id")
                if rid in ids:
                    raise KnowledgeRevalidationError("reviewers must be distinct")
                ids.add(rid)
                if review.get("claim_digest") != head["digest"]:
                    raise KnowledgeRevalidationError("reviewer must attest to current claim digest")
                if review.get("resolution") != resolution:
                    raise KnowledgeRevalidationError("reviewer disagreement; no resolution")
                _required(review.get("rationale"), "review rationale")
                _required(review.get("attestation"), "review attestation")
                _timestamp(review.get("reviewed_at"), "reviewed_at")
                votes.add(review["resolution"])
            if len(votes) != 1:
                raise KnowledgeRevalidationError("reviewer disagreement; no resolution")
            if not isinstance(authority, dict) or authority.get("authorized") is not True:
                raise KnowledgeRevalidationError("separate authorized authority required")
            aid = _required(authority.get("authority_id"), "authority_id")
            if aid in ids or authority.get("claim_digest") != head["digest"] or authority.get("resolution") != resolution:
                raise KnowledgeRevalidationError("authority must be separate and attest to the exact decision and claim digest")
            _required(authority.get("authorization_basis"), "authorization_basis")
            _required(authority.get("attestation"), "authority attestation")
            _timestamp(authority.get("approved_at"), "approved_at")
            if resolution == "SUPERSEDE":
                replacement_proposition = _required(replacement_proposition, "replacement_proposition")
            record = dict(head["record"])
            record["revision"] = head["revision"] + 1
            record["previous_revision_digest"] = head["digest"]
            record["reviewed_at"] = reviewed_at
            record["resolution"] = resolution
            record["reviewer_decisions"] = reviewer_decisions
            record["authority"] = authority
            record["status"] = {"REAFFIRM": "SUPPORTED", "SUPERSEDE": "SUPERSEDED", "WITHDRAW": "WITHDRAWN"}[resolution]
            if resolution == "SUPERSEDE":
                record["proposition"] = replacement_proposition
            if resolution == "WITHDRAW":
                record["withdrawal_reason"] = _required(authority.get("reason"), "withdrawal reason")
            record["created_at"] = reviewed_at
            self._insert_claim(record)
            event = {"schema": "imia.scientific-claim-revalidation-resolution/1.0",
                     "event_id": uuid.uuid4().hex, "claim_id": claim_id,
                     "from_revision": head["revision"], "to_revision": record["revision"],
                     "prior_digest": head["digest"], "resolution": resolution,
                     "status": record["status"], "reviewed_at": reviewed_at,
                     "reviewer_ids": sorted(ids), "authority_id": aid}
            event["ledger_record_hash"] = self._append_event(event)
            return record

    def get_claim(self, claim_id):
        head = self._head(_required(claim_id, "claim_id"))
        return {**head["record"], "current_status": head["status"], "current_digest": head["digest"]}

    def claim_history(self, claim_id):
        rows = self.db.execute("SELECT claim_json FROM claims WHERE claim_id=? ORDER BY revision", (claim_id,)).fetchall()
        return [json.loads(row[0]) for row in rows]

    def verify_ledger(self):
        previous = GENESIS
        for payload, stored_previous, stored_hash in self.db.execute(
                "SELECT event_json,previous_hash,record_hash FROM revalidation_events ORDER BY seq"):
            if stored_previous != previous or hashlib.sha256((previous + payload).encode()).hexdigest() != stored_hash:
                return {"valid": False, "reason": "event hash-chain mismatch"}
            previous = stored_hash
        return {"valid": True, "events": self.db.execute("SELECT COUNT(*) FROM revalidation_events").fetchone()[0],
                "final_hash": previous}

    def close(self):
        self.db.close()
