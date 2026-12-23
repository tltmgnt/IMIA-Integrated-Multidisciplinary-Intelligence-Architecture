"""Human-governed scientific adjudication and TECT-X state transitions (M40).

This module validates reviewer attestations and records a governed decision.
It does not authenticate identities, verify digital signatures, or replace
institutional, ethics, or domain-expert review.
"""
import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone

GENESIS = "0" * 64
HEX64 = re.compile(r"^[0-9a-f]{64}$")
DECISIONS = {"SUPPORT", "REJECT", "INCONCLUSIVE", "FURTHER_TESTING"}
TECTX_STATES = {
    "SUPPORT": "SUPPORTED",
    "REJECT": "REJECTED",
    "INCONCLUSIVE": "INCONCLUSIVE",
    "FURTHER_TESTING": "FURTHER TESTING",
}


class ScientificAdjudicationError(ValueError):
    """Invalid scientific adjudication or TECT-X transition."""


def _json(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise ScientificAdjudicationError("value must be finite JSON-compatible data")


def _digest(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ScientificAdjudicationError(name + " must be non-empty text")
    return value.strip()


def _time(value, name):
    if not isinstance(value, str):
        raise ScientificAdjudicationError(name + " must be timezone-aware ISO-8601")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ScientificAdjudicationError(name + " must be timezone-aware ISO-8601")
    if parsed.tzinfo is None:
        raise ScientificAdjudicationError(name + " must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat()


class AutonomousScientificResultAdjudicator:
    """Record multi-reviewer decisions and controlled TECT-X transitions."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS scientific_adjudications (
          seq INTEGER PRIMARY KEY AUTOINCREMENT, adjudication_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TRIGGER IF NOT EXISTS adjudications_no_update
        BEFORE UPDATE ON scientific_adjudications
        BEGIN SELECT RAISE(ABORT, 'append-only adjudication ledger'); END;
        CREATE TRIGGER IF NOT EXISTS adjudications_no_delete
        BEFORE DELETE ON scientific_adjudications
        BEGIN SELECT RAISE(ABORT, 'append-only adjudication ledger'); END;
        """)
        self.db.commit()

    @staticmethod
    def validate_m39_package(package):
        if not isinstance(package, dict) or package.get("schema") != "imia.autonomous-experimental-evidence-verification/1.0":
            raise ScientificAdjudicationError("valid M39 evidence-verification report required")
        _text(package.get("report_id"), "M39 report_id")
        adjudication = package.get("adjudication")
        if not isinstance(adjudication, dict):
            raise ScientificAdjudicationError("M39 adjudication block is required")
        if adjudication.get("scientific_claim_accepted") is not False:
            raise ScientificAdjudicationError("M39 input must not already accept the scientific claim")
        if adjudication.get("hypothesis_updated") is not False:
            raise ScientificAdjudicationError("M39 input must not already update the hypothesis")
        if adjudication.get("tect_x_transition_authorized") is not False:
            raise ScientificAdjudicationError("M39 must not pre-authorize a TECT-X transition")
        if adjudication.get("state") not in {"VERIFIED_EVIDENCE_PENDING_ADJUDICATION", "INCOMPLETE", "INCONCLUSIVE"}:
            raise ScientificAdjudicationError("unsupported M39 evidence state")
        upstream = package.get("upstream")
        if not isinstance(upstream, dict):
            raise ScientificAdjudicationError("M39 upstream binding is required")
        _text(upstream.get("m38_execution_report_id"), "M38 report ID")
        digest = upstream.get("m38_execution_report_digest")
        if not isinstance(digest, str) or not HEX64.fullmatch(digest):
            raise ScientificAdjudicationError("M39 must be bound to a valid M38 report digest")
        return adjudication["state"]

    @staticmethod
    def _reviewers(reviews, package_digest, minimum_reviewers):
        if isinstance(minimum_reviewers, bool) or not isinstance(minimum_reviewers, int) or minimum_reviewers < 2:
            raise ScientificAdjudicationError("minimum_reviewers must be an integer of at least two")
        if not isinstance(reviews, list) or len(reviews) < minimum_reviewers:
            raise ScientificAdjudicationError("independent reviewer quorum not met")
        seen = set()
        normalized = []
        for review in reviews:
            if not isinstance(review, dict):
                raise ScientificAdjudicationError("reviewer decisions must be objects")
            rid = _text(review.get("reviewer_id"), "reviewer_id")
            if rid in seen:
                raise ScientificAdjudicationError("reviewer identities must be unique")
            seen.add(rid)
            _text(review.get("qualification"), "reviewer.qualification")
            _text(review.get("role"), "reviewer.role")
            _text(review.get("rationale"), "reviewer.rationale")
            _time(review.get("reviewed_at"), "reviewer.reviewed_at")
            _text(review.get("attestation"), "reviewer.attestation")
            if review.get("conflict_of_interest") != "NONE_DECLARED":
                raise ScientificAdjudicationError("each reviewer must declare NONE_DECLARED conflicts")
            if review.get("package_digest") != package_digest:
                raise ScientificAdjudicationError("reviewer must attest to the exact M39 package digest")
            decision = review.get("decision")
            if decision not in DECISIONS:
                raise ScientificAdjudicationError("reviewer decision is invalid")
            normalized.append({
                "reviewer_id": rid, "qualification": review["qualification"].strip(),
                "role": review["role"].strip(), "decision": decision,
                "rationale": review["rationale"].strip(),
                "reviewed_at": _time(review["reviewed_at"], "reviewed_at"),
                "conflict_of_interest": "NONE_DECLARED",
                "package_digest": package_digest,
                "attestation": review["attestation"].strip(),
            })
        return normalized

    @staticmethod
    def _authority(authority, decision, package_digest, reviewer_ids):
        if not isinstance(authority, dict):
            raise ScientificAdjudicationError("authorized adjudication authority record is required")
        aid = _text(authority.get("authority_id"), "authority_id")
        _text(authority.get("role"), "authority.role")
        _text(authority.get("authorization_basis"), "authority.authorization_basis")
        _text(authority.get("attestation"), "authority.attestation")
        _time(authority.get("approved_at"), "authority.approved_at")
        if authority.get("authorized") is not True:
            raise ScientificAdjudicationError("authority must explicitly attest authorization")
        if authority.get("decision") != decision:
            raise ScientificAdjudicationError("authority decision must match reviewer consensus")
        if authority.get("package_digest") != package_digest:
            raise ScientificAdjudicationError("authority must attest to exact M39 package digest")
        if aid in reviewer_ids:
            raise ScientificAdjudicationError("adjudication authority must be separate from reviewers")
        return {"authority_id": aid, "role": authority["role"].strip(),
                "authorization_basis": authority["authorization_basis"].strip(),
                "authorized": True, "decision": decision,
                "package_digest": package_digest,
                "approved_at": _time(authority["approved_at"], "authority.approved_at"),
                "attestation": authority["attestation"].strip()}

    def adjudicate(self, *, m39_package, reviewer_decisions, adjudication_authority,
                   prior_tectx_state="UNDER REVIEW", minimum_reviewers=2, now=None):
        m39_state = self.validate_m39_package(m39_package)
        if prior_tectx_state != "UNDER REVIEW":
            raise ScientificAdjudicationError("only UNDER REVIEW cases may transition through M40")
        package_digest = _digest(m39_package)
        reviews = self._reviewers(reviewer_decisions, package_digest, minimum_reviewers)
        decisions = {r["decision"] for r in reviews}
        if len(decisions) != 1:
            raise ScientificAdjudicationError("reviewer disagreement: no transition; resolve through further review")
        decision = next(iter(decisions))
        reviewer_ids = [r["reviewer_id"] for r in reviews]
        authority = self._authority(adjudication_authority, decision, package_digest, reviewer_ids)
        if decision == "SUPPORT" and m39_state != "VERIFIED_EVIDENCE_PENDING_ADJUDICATION":
            raise ScientificAdjudicationError("SUPPORT requires all M39 evidence gates to be complete")
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise ScientificAdjudicationError("now must be timezone-aware")
        created = timestamp.astimezone(timezone.utc).isoformat()
        next_state = TECTX_STATES[decision]
        record = {
            "schema": "imia.autonomous-scientific-result-adjudication/1.0",
            "adjudication_id": uuid.uuid4().hex,
            "created_at": created,
            "upstream": {"m39_report_id": m39_package["report_id"],
                         "m39_package_digest": package_digest,
                         "m38_execution_report_id": m39_package["upstream"]["m38_execution_report_id"],
                         "m38_execution_report_digest": m39_package["upstream"]["m38_execution_report_digest"]},
            "evidence_state_at_review": m39_state,
            "reviewer_quorum": {"required": minimum_reviewers, "received": len(reviews),
                                "independent_ids": reviewer_ids, "unanimous": True},
            "reviewer_decisions": reviews,
            "adjudication_authority": authority,
            "decision": decision,
            "tect_x_transition": {"from": prior_tectx_state, "to": next_state,
                                  "authorized": True, "basis": "UNANIMOUS_REVIEWER_DECISION_AND_SEPARATE_AUTHORITY_ATTESTATION"},
            "governance": {"decision_is_human_attested": True,
                           "identity_and_attestation_authenticity_independently_verified": False,
                           "scientific_claim_accepted": decision == "SUPPORT",
                           "hypothesis_updated": decision == "SUPPORT",
                           "automatic_acceptance": False,
                           "limitations": [
                               "Reviewer and authority attestations are recorded but not cryptographically authenticated by this module.",
                               "Qualifications, institutional authority, independence, and conflict declarations require external governance verification.",
                               "The module does not independently reproduce experiments, inspect source artifacts, or recompute statistical analyses.",
                               "A SUPPORTED transition records an authorized human adjudication; it is not a universal proof of truth."
                           ]},
        }
        return self._append(record)

    def _append(self, record):
        payload = _json(record)
        row = self.db.execute("SELECT record_hash FROM scientific_adjudications ORDER BY seq DESC LIMIT 1").fetchone()
        previous = row[0] if row else GENESIS
        digest = hashlib.sha256((previous + payload).encode("utf-8")).hexdigest()
        self.db.execute("INSERT INTO scientific_adjudications(adjudication_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                        (record["adjudication_id"], payload, previous, digest, record["created_at"]))
        self.db.commit()
        record["ledger"] = {"previous_hash": previous, "record_hash": digest,
                            "integrity": "HASH_LINKED_APPEND_ONLY"}
        return record

    def verify_ledger(self):
        previous = GENESIS
        rows = self.db.execute("SELECT report_json,previous_hash,record_hash FROM scientific_adjudications ORDER BY seq").fetchall()
        for payload, stored_previous, stored_hash in rows:
            if stored_previous != previous:
                return {"valid": False, "reason": "previous hash mismatch"}
            if hashlib.sha256((previous + payload).encode("utf-8")).hexdigest() != stored_hash:
                return {"valid": False, "reason": "record hash mismatch"}
            previous = stored_hash
        return {"valid": True, "records": len(rows), "final_hash": previous}
