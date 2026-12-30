"""IRRL-Ω gateway: durable review workflow and read-only claim-governance adapter.

The gateway records reviewer attestations and review events. It does not verify
identity, certify independence, authenticate external sources, or promote claims.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any

from .campaign_evidence_registry import canonical_digest
from .evidence import EvidenceRecord
from .proof_registry import ProofRegistry
from .research_event_store import ResearchEventStore

SCHEMA = "imia.irrl.gateway.v1"
TERMINAL_REVIEW_STATES = {"ACCEPTED_AS_REVIEW", "REVISION_REQUESTED"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


class ReviewGatewayError(ValueError):
    """Raised when an invitation, assignment, report, or event is invalid."""


class IndependentReviewGateway:
    """SQLite-backed append-only review journal over existing IMIA registries.

    The journal is a local hash chain, not a distributed trust anchor. Callers
    remain responsible for backing up the database and persisting registry
    snapshots. Claim status is never changed by this adapter.
    """

    def __init__(self, database: str | Path, proof_registry: ProofRegistry,
                 evidence_registry: Any):
        self.database = str(database)
        self.proof_registry = proof_registry
        self.evidence_registry = evidence_registry
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        with closing(self._connect()) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS irrl_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    event_type TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL UNIQUE
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS irrl_invitations (
                    invitation_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    state TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS irrl_reviewers (
                    reviewer_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS irrl_invitation_sources (
                    source_review_request_id TEXT PRIMARY KEY,
                    invitation_id TEXT NOT NULL UNIQUE,
                    FOREIGN KEY(invitation_id) REFERENCES irrl_invitations(invitation_id)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS irrl_assignments (
                    review_id TEXT PRIMARY KEY,
                    invitation_id TEXT NOT NULL,
                    reviewer_id TEXT NOT NULL,
                    dossier_revision INTEGER NOT NULL,
                    dossier_digest TEXT NOT NULL,
                    state TEXT NOT NULL,
                    FOREIGN KEY(invitation_id) REFERENCES irrl_invitations(invitation_id),
                    FOREIGN KEY(reviewer_id) REFERENCES irrl_reviewers(reviewer_id)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS irrl_reports (
                    report_id TEXT PRIMARY KEY,
                    review_id TEXT NOT NULL UNIQUE,
                    payload_json TEXT NOT NULL,
                    report_digest TEXT NOT NULL,
                    FOREIGN KEY(review_id) REFERENCES irrl_assignments(review_id)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS irrl_audits (
                    audit_id TEXT PRIMARY KEY,
                    review_id TEXT NOT NULL UNIQUE,
                    auditor_id TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY(review_id) REFERENCES irrl_assignments(review_id)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS irrl_governance_decisions (
                    decision_id TEXT PRIMARY KEY,
                    review_id TEXT NOT NULL UNIQUE,
                    decision TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY(review_id) REFERENCES irrl_assignments(review_id)
                )
            """)
            db.executescript("""
                CREATE TRIGGER IF NOT EXISTS irrl_events_no_update
                BEFORE UPDATE ON irrl_events BEGIN
                    SELECT RAISE(ABORT, 'IRRL event journal is append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS irrl_events_no_delete
                BEFORE DELETE ON irrl_events BEGIN
                    SELECT RAISE(ABORT, 'IRRL event journal is append-only');
                END;
            """)

    def _append_event(self, db: sqlite3.Connection, event_type: str,
                      payload: dict[str, Any], event_id: str) -> str:
        previous = db.execute(
            "SELECT event_hash FROM irrl_events ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        previous_hash = previous["event_hash"] if previous else "0" * 64
        occurred_at = _now()
        body = {
            "event_id": event_id,
            "event_type": event_type,
            "occurred_at": occurred_at,
            "payload": payload,
            "previous_hash": previous_hash,
        }
        event_hash = _digest(body)
        db.execute(
            """INSERT INTO irrl_events
               (event_id,event_type,occurred_at,payload_json,previous_hash,event_hash)
               VALUES (?,?,?,?,?,?)""",
            (event_id, event_type, occurred_at, _canonical(payload), previous_hash, event_hash),
        )
        return event_hash

    def verify_event_chain(self) -> dict[str, Any]:
        """Recompute every journal link; proves internal consistency, not authorship."""
        with self._connect() as db:
            rows = db.execute("SELECT * FROM irrl_events ORDER BY sequence").fetchall()
        previous_hash = "0" * 64
        for row in rows:
            payload = json.loads(row["payload_json"])
            body = {
                "event_id": row["event_id"],
                "event_type": row["event_type"],
                "occurred_at": row["occurred_at"],
                "payload": payload,
                "previous_hash": previous_hash,
            }
            expected = _digest(body)
            if row["previous_hash"] != previous_hash or row["event_hash"] != expected:
                return {"valid": False, "sequence": row["sequence"], "events_checked": row["sequence"] - 1}
            previous_hash = expected
        return {"valid": True, "events_checked": len(rows), "head_hash": previous_hash}

    def create_invitation(self, *, invitation_id: str, campaign_id: str,
                          claim_id: str, dossier_revision: int, dossier_digest: str,
                          evidence_ids: tuple[str, ...], authors: tuple[str, ...],
                          scope: tuple[str, ...], expires_at: str | None = None,
                          source_review_request_id: str | None = None) -> dict[str, Any]:
        claims = {claim.id: claim for claim in self.proof_registry.claims}
        if claim_id not in claims:
            raise ReviewGatewayError(f"unknown claim: {claim_id}")
        if not invitation_id.strip() or not campaign_id.strip() or dossier_revision < 1:
            raise ReviewGatewayError("invitation identity, campaign, and positive revision are required")
        if len(dossier_digest) != 64 or any(c not in "0123456789abcdef" for c in dossier_digest.lower()):
            raise ReviewGatewayError("dossier_digest must be a SHA-256 hex digest")
        if not evidence_ids or not scope:
            raise ReviewGatewayError("at least one evidence ID and one review scope are required")
        if len(set(evidence_ids)) != len(evidence_ids) or len(set(scope)) != len(scope):
            raise ReviewGatewayError("duplicate evidence IDs or scope entries are not allowed")
        if not set(evidence_ids).issubset(set(claims[claim_id].evidence_ids)):
            raise ReviewGatewayError("invitation references evidence not linked to the claim")
        for evidence_id in evidence_ids:
            try:
                self.evidence_registry.resolve_evidence(evidence_id)
            except (KeyError, AttributeError) as exc:
                raise ReviewGatewayError(f"unknown evidence ID: {evidence_id}") from exc
        payload = {
            "schema": SCHEMA, "invitation_id": invitation_id, "campaign_id": campaign_id,
            "claim_id": claim_id, "dossier_revision": dossier_revision,
            "dossier_digest": dossier_digest, "evidence_ids": list(evidence_ids),
            "authors": list(authors), "scope": list(scope), "expires_at": expires_at,
            "source_review_request_id": source_review_request_id,
            "created_at": _now(),
        }
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute("INSERT INTO irrl_invitations VALUES (?,?,?)",
                           (invitation_id, _canonical(payload), "OPEN"))
                if source_review_request_id is not None:
                    if not source_review_request_id.strip():
                        raise ReviewGatewayError("source review request ID must not be empty")
                    db.execute(
                        "INSERT INTO irrl_invitation_sources VALUES (?,?)",
                        (source_review_request_id, invitation_id),
                    )
                self._append_event(db, "INVITATION_CREATED", payload, f"invite:{invitation_id}")
            except sqlite3.IntegrityError as exc:
                raise ReviewGatewayError(
                    "invitation ID or source review request already used"
                ) from exc
        return payload

    def create_invitation_from_evidence_review_request(
        self, *, research_event_store: ResearchEventStore, session_id: str,
        review_request_id: str, invitation_id: str, campaign_id: str,
        authors: tuple[str, ...], scope: tuple[str, ...],
        expires_at: str | None = None,
    ) -> dict[str, Any]:
        """Create one IRRL invitation from a verified CNF review-request event.

        The source ResearchEventStore history is fully revalidated. Assessment,
        occurrence, claim, registry-state, and evidence-record digests must still
        match current state. A unique source key makes each request single-use.
        This creates a review invitation only; it does not promote evidence or
        change claim state.
        """
        if not isinstance(research_event_store, ResearchEventStore):
            raise TypeError("research_event_store must be ResearchEventStore")
        if not isinstance(session_id, str) or not session_id.strip():
            raise ReviewGatewayError("session_id is required")
        if not isinstance(review_request_id, str) or not review_request_id.strip():
            raise ReviewGatewayError("review_request_id is required")
        history = research_event_store.read_events(session_id)
        requests = [
            event for event in history
            if event.get("event_type") == "CNF_EVIDENCE_REVIEW_REQUESTED"
            and event.get("payload", {}).get("review_request_id") == review_request_id
        ]
        if len(requests) != 1:
            raise ReviewGatewayError("review request must resolve exactly once in verified session")
        request_event = requests[0]
        payload = request_event.get("payload", {})
        if payload.get("review_state") != "REQUESTED":
            raise ReviewGatewayError("review request is not in REQUESTED state")
        if payload.get("tect_x_governance") != "HUMAN_REVIEW_REQUIRED":
            raise ReviewGatewayError("review request does not require human review")
        if payload.get("claim_state_transition") != "NONE" or payload.get("evidence_promotion") != "NOT_AUTHORIZED":
            raise ReviewGatewayError("review request contains unauthorized governance state")
        if payload.get("scientific_truth_established") is not False:
            raise ReviewGatewayError("review request cannot assert scientific truth")

        assessments = [
            event for event in history
            if event.get("event_type") == "CNF_INPUT_ASSESSMENT_RECORDED"
            and event.get("payload", {}).get("assessment_id") == payload.get("assessment_id")
        ]
        if len(assessments) != 1:
            raise ReviewGatewayError("source assessment must resolve exactly once")
        assessment = assessments[0]
        if (assessment.get("event_digest") != payload.get("assessment_event_digest")
                or assessment.get("payload", {}).get("candidate_only") is not True
                or assessment.get("payload", {}).get("assessment_status") != "ASSESSED"):
            raise ReviewGatewayError("source assessment digest or authority state mismatch")
        raw_occurrences = assessment["payload"].get("candidate_occurrences", [])
        if not isinstance(raw_occurrences, list) or any(
            not isinstance(item, dict)
            or not isinstance(item.get("occurrence_id"), str)
            or not item.get("occurrence_id").strip()
            for item in raw_occurrences
        ):
            raise ReviewGatewayError("source assessment candidate occurrences are malformed")
        available = {item["occurrence_id"] for item in raw_occurrences}
        selected = payload.get("candidate_occurrence_ids")
        if (not isinstance(selected, list) or not selected
                or any(not isinstance(item, str) or not item.strip() for item in selected)
                or len(selected) != len(set(selected))
                or not set(selected).issubset(available)):
            raise ReviewGatewayError("review request candidate occurrences are invalid")

        if self.proof_registry.validate():
            raise ReviewGatewayError("proof registry must validate before invitation")
        claims = [claim for claim in self.proof_registry.claims
                  if claim.id == payload.get("claim_id")]
        if len(claims) != 1:
            raise ReviewGatewayError("review request claim must resolve exactly once")
        claim = claims[0]
        if payload.get("claim_statement_digest") != canonical_digest(claim.statement):
            raise ReviewGatewayError("claim statement changed after review request")
        if payload.get("registry_state_digest") != canonical_digest(self.evidence_registry.to_dict()):
            raise ReviewGatewayError("evidence registry changed after review request")

        evidence_refs = payload.get("registered_evidence")
        if not isinstance(evidence_refs, list) or not evidence_refs:
            raise ReviewGatewayError("review request has no registered evidence references")
        evidence_ids = []
        for ref in evidence_refs:
            evidence_id = ref.get("evidence_id") if isinstance(ref, dict) else None
            if not isinstance(evidence_id, str) or not evidence_id.strip():
                raise ReviewGatewayError("review request evidence reference is malformed")
            if evidence_id in evidence_ids or evidence_id not in claim.evidence_ids:
                raise ReviewGatewayError("review request evidence is duplicate or not linked to claim")
            try:
                record = self.evidence_registry.resolve_evidence(evidence_id)
            except (KeyError, AttributeError) as exc:
                raise ReviewGatewayError(f"review request evidence is unavailable: {evidence_id}") from exc
            if record.validate() or record.digest() != ref.get("record_digest"):
                raise ReviewGatewayError(f"review request evidence digest mismatch: {evidence_id}")
            if (record.source_id != ref.get("source_id")
                    or record.locator != ref.get("locator")
                    or record.evidence_type != ref.get("evidence_type")):
                raise ReviewGatewayError(f"review request evidence provenance mismatch: {evidence_id}")
            evidence_ids.append(evidence_id)

        return self.create_invitation(
            invitation_id=invitation_id, campaign_id=campaign_id,
            claim_id=claim.id, dossier_revision=1,
            dossier_digest=request_event["event_digest"],
            evidence_ids=tuple(evidence_ids), authors=authors, scope=scope,
            expires_at=expires_at, source_review_request_id=review_request_id,
        )

    def register_reviewer(self, *, reviewer_id: str, expertise: tuple[str, ...],
                          identity_assurance: str, conflict_declaration: str,
                          conflict_details: tuple[str, ...] = ()) -> dict[str, Any]:
        if not reviewer_id.strip() or not expertise or not all(item.strip() for item in expertise):
            raise ReviewGatewayError("reviewer ID and nonempty expertise are required")
        if identity_assurance not in {"SELF_ATTESTED", "EMAIL_CONFIRMED", "INSTITUTION_VERIFIED"}:
            raise ReviewGatewayError("unsupported identity-assurance label")
        if conflict_declaration not in {"DECLARED_NONE", "DECLARED_CONFLICT"}:
            raise ReviewGatewayError("explicit conflict declaration is required")
        if conflict_declaration == "DECLARED_CONFLICT" and not conflict_details:
            raise ReviewGatewayError("declared conflicts require a description")
        payload = {
            "reviewer_id": reviewer_id, "expertise": list(expertise),
            "identity_assurance": identity_assurance,
            "conflict_declaration": conflict_declaration,
            "conflict_details": list(conflict_details), "registered_at": _now(),
        }
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute("INSERT INTO irrl_reviewers VALUES (?,?)",
                           (reviewer_id, _canonical(payload)))
                self._append_event(db, "REVIEWER_REGISTERED", payload, f"reviewer:{reviewer_id}")
            except sqlite3.IntegrityError as exc:
                raise ReviewGatewayError("reviewer ID already registered") from exc
        return payload

    def assign(self, *, review_id: str, invitation_id: str, reviewer_id: str) -> dict[str, Any]:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            invitation_row = db.execute(
                "SELECT payload_json,state FROM irrl_invitations WHERE invitation_id=?",
                (invitation_id,),
            ).fetchone()
            reviewer_row = db.execute(
                "SELECT payload_json FROM irrl_reviewers WHERE reviewer_id=?", (reviewer_id,)
            ).fetchone()
            if invitation_row is None or reviewer_row is None:
                raise ReviewGatewayError("unknown invitation or reviewer")
            if invitation_row["state"] != "OPEN":
                raise ReviewGatewayError("invitation is not open")
            invitation = json.loads(invitation_row["payload_json"])
            reviewer = json.loads(reviewer_row["payload_json"])
            if reviewer["conflict_declaration"] != "DECLARED_NONE":
                raise ReviewGatewayError("reviewer declared a conflict and cannot be assigned")
            if reviewer_id in invitation["authors"]:
                raise ReviewGatewayError("dossier authors cannot review their own dossier")
            if not set(reviewer["expertise"]).intersection(invitation["scope"]):
                raise ReviewGatewayError("reviewer expertise does not match any declared review scope")
            payload = {
                "review_id": review_id, "invitation_id": invitation_id,
                "reviewer_id": reviewer_id, "dossier_revision": invitation["dossier_revision"],
                "dossier_digest": invitation["dossier_digest"], "assigned_at": _now(),
            }
            try:
                db.execute(
                    """INSERT INTO irrl_assignments
                       (review_id,invitation_id,reviewer_id,dossier_revision,dossier_digest,state)
                       VALUES (?,?,?,?,?,?)""",
                    (review_id, invitation_id, reviewer_id, invitation["dossier_revision"],
                     invitation["dossier_digest"], "ASSIGNED"),
                )
                self._append_event(db, "REVIEW_ASSIGNED", payload, f"assign:{review_id}")
            except sqlite3.IntegrityError as exc:
                raise ReviewGatewayError("review ID already assigned") from exc
        return payload

    def submit_report(self, *, report_id: str, review_id: str, reviewer_id: str,
                      dossier_revision: int, dossier_digest: str, scope: tuple[str, ...],
                      findings: tuple[dict[str, Any], ...], build_outcome: str,
                      experiment_outcome: str, mathematical_assessment: str,
                      conclusion: str, limitations: tuple[str, ...]) -> dict[str, Any]:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            assignment = db.execute(
                """SELECT a.*,i.payload_json FROM irrl_assignments a
                   JOIN irrl_invitations i USING(invitation_id) WHERE a.review_id=?""",
                (review_id,),
            ).fetchone()
            if assignment is None or assignment["state"] != "ASSIGNED":
                raise ReviewGatewayError("review is not in an assignable submission state")
            invitation = json.loads(assignment["payload_json"])
            if reviewer_id != assignment["reviewer_id"]:
                raise ReviewGatewayError("only the assigned reviewer may submit this report")
            if dossier_revision != assignment["dossier_revision"] or dossier_digest != assignment["dossier_digest"]:
                raise ReviewGatewayError("stale dossier revision or digest")
            if not scope or not set(scope).issubset(set(invitation["scope"])):
                raise ReviewGatewayError("report scope must be a nonempty subset of the invitation scope")
            allowed_evidence = set(invitation["evidence_ids"])
            seen_findings: set[str] = set()
            for finding in findings:
                finding_id = finding.get("finding_id", "")
                refs = finding.get("evidence_ids", [])
                if not finding_id or finding_id in seen_findings:
                    raise ReviewGatewayError("finding IDs must be present and unique")
                seen_findings.add(finding_id)
                if not refs or not set(refs).issubset(allowed_evidence):
                    raise ReviewGatewayError("each finding must cite allowed dossier evidence")
            vocab = {
                "build": {"NOT_RUN", "REPRODUCED", "NOT_REPRODUCED", "INCONCLUSIVE"},
                "experiment": {"NOT_RUN", "REPRODUCED", "NOT_REPRODUCED", "INCONCLUSIVE"},
                "math": {"NOT_ASSESSED", "REVIEW_COMPLETED", "OBJECTION_RAISED", "INCONCLUSIVE"},
            }
            if build_outcome not in vocab["build"] or experiment_outcome not in vocab["experiment"] or mathematical_assessment not in vocab["math"]:
                raise ReviewGatewayError("invalid reproduction or mathematical-assessment vocabulary")
            if not conclusion.strip():
                raise ReviewGatewayError("a scoped conclusion is required")
            payload = {
                "schema": "imia.irrl.review-report.v1", "report_id": report_id,
                "review_id": review_id, "reviewer_id": reviewer_id,
                "campaign_id": invitation["campaign_id"], "claim_id": invitation["claim_id"],
                "dossier_revision": dossier_revision, "dossier_digest": dossier_digest,
                "scope": list(scope), "findings": list(findings),
                "build_outcome": build_outcome, "experiment_outcome": experiment_outcome,
                "mathematical_assessment": mathematical_assessment,
                "conclusion": conclusion, "limitations": list(limitations),
                "submitted_at": _now(),
            }
            report_digest = _digest(payload)
            try:
                db.execute("INSERT INTO irrl_reports VALUES (?,?,?,?)",
                           (report_id, review_id, _canonical(payload), report_digest))
                db.execute("UPDATE irrl_assignments SET state='SUBMITTED' WHERE review_id=?",
                           (review_id,))
                self._append_event(db, "REPORT_SUBMITTED", {
                    "report_id": report_id, "review_id": review_id,
                    "report_digest": report_digest, "dossier_revision": dossier_revision,
                }, f"report:{report_id}")
            except sqlite3.IntegrityError as exc:
                raise ReviewGatewayError("report ID or review submission already exists") from exc

        # Link review as evidence to the existing claim without changing its state.
        claim_map = {claim.id: claim for claim in self.proof_registry.claims}
        claim = claim_map.get(invitation["claim_id"])
        if claim is None:
            raise ReviewGatewayError("claim disappeared from proof registry")
        evidence = EvidenceRecord(
            evidence_id=f"irrl-review:{report_id}",
            source_id=f"irrl-review:{review_id}",
            locator=f"sqlite://{Path(self.database).name}#report={report_id}",
            evidence_type="independent_review_report",
            collected_at=payload["submitted_at"],
            method="irrl_gateway_submission_v1",
            description="Researcher-submitted review report; not a claim assessment.",
            metadata={"report_id": report_id, "report_digest": report_digest,
                      "review_id": review_id, "dossier_revision": dossier_revision,
                      "dossier_digest": dossier_digest, "assessment": "UNASSESSED_BY_GATEWAY"},
        )
        # Apply the in-memory registry changes with compensation. SQLite already
        # contains the report; if this adapter step fails, the report remains
        # durable and the caller receives an explicit link failure rather than
        # a silently inconsistent success response.
        original_claims = self.proof_registry.claims
        evidence_registered = False
        try:
            self.evidence_registry.register_evidence(evidence)
            evidence_registered = True
            updated = replace(
                claim,
                evidence_ids=tuple(sorted(set(claim.evidence_ids) | {evidence.evidence_id})),
                provenance=tuple(sorted(set(claim.provenance) | {f"irrl-review:{report_id}"})),
            )
            self.proof_registry.claims = [
                updated if item.id == claim.id else item for item in original_claims
            ]
            errors = self.proof_registry.validate()
            if errors:
                raise ReviewGatewayError(
                    "claim registry became invalid while linking review evidence: "
                    + "; ".join(errors)
                )
        except Exception:
            self.proof_registry.claims = original_claims
            if evidence_registered:
                self.evidence_registry.evidence.pop(evidence.evidence_id, None)
            raise
        return {"report": payload, "report_digest": report_digest,
                "review_evidence_id": evidence.evidence_id,
                "claim_status": claim.status, "claim_status_changed": False}

    def record_independent_audit(self, *, audit_id: str, review_id: str,
                                 auditor_id: str, report_digest: str,
                                 outcome: str, findings: tuple[str, ...]) -> dict[str, Any]:
        """Record a separate audit; the assigned reviewer cannot audit their own report."""
        if outcome not in {"COMPLETE", "INCOMPLETE", "PROVENANCE_ISSUE"}:
            raise ReviewGatewayError("invalid independent-audit outcome")
        if not auditor_id.strip() or not findings:
            raise ReviewGatewayError("auditor identity and audit findings are required")
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            assignment = db.execute(
                "SELECT reviewer_id,state FROM irrl_assignments WHERE review_id=?",
                (review_id,),
            ).fetchone()
            report = db.execute(
                "SELECT report_digest FROM irrl_reports WHERE review_id=?", (review_id,)
            ).fetchone()
            if assignment is None or report is None or assignment["state"] != "SUBMITTED":
                raise ReviewGatewayError("only a submitted review can undergo independent audit")
            if auditor_id == assignment["reviewer_id"]:
                raise ReviewGatewayError("assigned reviewer cannot independently audit their own report")
            if report["report_digest"] != report_digest:
                raise ReviewGatewayError("audit report digest does not match submitted report")
            payload = {
                "audit_id": audit_id, "review_id": review_id, "auditor_id": auditor_id,
                "report_digest": report_digest, "outcome": outcome,
                "findings": list(findings), "audited_at": _now(),
            }
            try:
                db.execute("INSERT INTO irrl_audits VALUES (?,?,?,?,?)",
                           (audit_id, review_id, auditor_id, outcome, _canonical(payload)))
                db.execute("UPDATE irrl_assignments SET state='AUDITED' WHERE review_id=?",
                           (review_id,))
                self._append_event(db, "INDEPENDENT_AUDIT_RECORDED", payload, f"audit:{audit_id}")
            except sqlite3.IntegrityError as exc:
                raise ReviewGatewayError("audit ID or review audit already exists") from exc
        return payload

    def record_governance_decision(self, *, decision_id: str, review_id: str,
                                   governance_actor: str, decision: str,
                                   rationale: str) -> dict[str, Any]:
        """Accept or return a review report; never accept or promote its scientific claim."""
        if decision not in {"ACCEPTED_AS_REVIEW", "REVISION_REQUESTED"}:
            raise ReviewGatewayError("governance decision must be ACCEPTED_AS_REVIEW or REVISION_REQUESTED")
        if not governance_actor.strip() or not rationale.strip():
            raise ReviewGatewayError("governance actor and rationale are required")
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            assignment = db.execute(
                "SELECT state,reviewer_id FROM irrl_assignments WHERE review_id=?", (review_id,)
            ).fetchone()
            audit = db.execute(
                "SELECT outcome,auditor_id FROM irrl_audits WHERE review_id=?", (review_id,)
            ).fetchone()
            if assignment is None or assignment["state"] != "AUDITED" or audit is None:
                raise ReviewGatewayError("governance requires a recorded independent audit")
            if audit["outcome"] != "COMPLETE":
                raise ReviewGatewayError("incomplete or adverse audit cannot be accepted as a review")
            if governance_actor in {assignment["reviewer_id"], audit["auditor_id"]}:
                raise ReviewGatewayError("reviewer and auditor cannot decide governance for the same report")
            payload = {
                "decision_id": decision_id, "review_id": review_id,
                "governance_actor": governance_actor, "decision": decision,
                "rationale": rationale, "claim_promotion": "NOT_PERMITTED",
                "decided_at": _now(),
            }
            try:
                db.execute("INSERT INTO irrl_governance_decisions VALUES (?,?,?,?)",
                           (decision_id, review_id, decision, _canonical(payload)))
                db.execute("UPDATE irrl_assignments SET state=? WHERE review_id=?",
                           (decision, review_id))
                self._append_event(db, "GOVERNANCE_DECISION_RECORDED", payload,
                                   f"governance:{decision_id}")
            except sqlite3.IntegrityError as exc:
                raise ReviewGatewayError("governance decision ID or review decision already exists") from exc
        return payload

    def get_report(self, report_id: str) -> dict[str, Any]:
        with self._connect() as db:
            row = db.execute("SELECT payload_json,report_digest FROM irrl_reports WHERE report_id=?",
                             (report_id,)).fetchone()
        if row is None:
            raise KeyError(report_id)
        payload = json.loads(row["payload_json"])
        if _digest(payload) != row["report_digest"]:
            raise ReviewGatewayError("stored report digest mismatch")
        return {"report": payload, "report_digest": row["report_digest"]}


    def get_review_disposition(self, review_id: str) -> dict[str, Any]:
        """Read a report, independent audit, and governance disposition as one bound record.

        ACCEPTED_AS_REVIEW means only that the review artifact passed the gateway's
        audit/governance workflow. It never accepts the underlying scientific claim.
        """
        with self._connect() as db:
            rows = db.execute(
                """
                SELECT a.reviewer_id, a.dossier_revision, a.dossier_digest, a.state,
                       r.payload_json AS report_json, r.report_digest,
                       au.audit_id, au.auditor_id, au.outcome AS audit_outcome,
                       au.payload_json AS audit_json,
                       gd.decision_id, gd.decision, gd.payload_json AS decision_json
                FROM irrl_assignments a
                LEFT JOIN irrl_reports r ON r.review_id = a.review_id
                LEFT JOIN irrl_audits au ON au.review_id = a.review_id
                LEFT JOIN irrl_governance_decisions gd ON gd.review_id = a.review_id
                WHERE a.review_id = ?
                """,
                (review_id,),
            ).fetchone()
        if rows is None:
            raise KeyError(review_id)
        if rows["report_json"] is None or rows["audit_json"] is None or rows["decision_json"] is None:
            raise ReviewGatewayError("review requires a submitted report, independent audit, and governance decision")

        report = json.loads(rows["report_json"])
        audit = json.loads(rows["audit_json"])
        decision = json.loads(rows["decision_json"])
        report_digest = rows["report_digest"]
        if _digest(report) != report_digest:
            raise ReviewGatewayError("stored report digest mismatch")
        if (
            report.get("review_id") != review_id
            or report.get("reviewer_id") != rows["reviewer_id"]
            or report.get("dossier_revision") != rows["dossier_revision"]
            or report.get("dossier_digest") != rows["dossier_digest"]
        ):
            raise ReviewGatewayError("stored report does not match its assigned review and frozen dossier")
        if audit.get("report_digest") != report_digest or audit.get("review_id") != review_id:
            raise ReviewGatewayError("independent audit is not bound to the stored report")
        if (
            audit.get("audit_id") != rows["audit_id"]
            or audit.get("auditor_id") != rows["auditor_id"]
            or audit.get("outcome") != rows["audit_outcome"]
        ):
            raise ReviewGatewayError("independent audit row and payload disagree")
        if (
            rows["state"] != rows["decision"]
            or decision.get("decision_id") != rows["decision_id"]
            or decision.get("review_id") != review_id
            or decision.get("decision") != rows["decision"]
            or not isinstance(decision.get("governance_actor"), str)
            or not decision.get("governance_actor", "").strip()
            or decision.get("claim_promotion") != "NOT_PERMITTED"
        ):
            raise ReviewGatewayError("governance decision row and payload disagree")
        if decision.get("governance_actor") in {rows["reviewer_id"], rows["auditor_id"]}:
            raise ReviewGatewayError("reviewer, auditor, and governance actor must be distinct")
        chain = self.verify_event_chain()
        if not chain.get("valid"):
            raise ReviewGatewayError("IRRL append-only event chain failed integrity verification")
        with self._connect() as db:
            event_rows = db.execute(
                "SELECT event_type, payload_json FROM irrl_events WHERE event_id IN (?, ?, ?)",
                (f"report:{report.get('report_id')}", f"audit:{audit.get('audit_id')}",
                 f"governance:{decision.get('decision_id')}"),
            ).fetchall()
        events = {
            row["event_type"]: json.loads(row["payload_json"])
            for row in event_rows
        }
        report_event = events.get("REPORT_SUBMITTED", {})
        audit_event = events.get("INDEPENDENT_AUDIT_RECORDED", {})
        governance_event = events.get("GOVERNANCE_DECISION_RECORDED", {})
        if (
            report_event.get("report_id") != report.get("report_id")
            or report_event.get("report_digest") != report_digest
            or report_event.get("review_id") != review_id
            or report_event.get("dossier_revision") != rows["dossier_revision"]
        ):
            raise ReviewGatewayError("report row is not bound to its append-only journal event")
        if (
            audit_event.get("audit_id") != audit.get("audit_id")
            or audit_event.get("review_id") != review_id
            or audit_event.get("report_digest") != report_digest
            or audit_event.get("auditor_id") != rows["auditor_id"]
            or audit_event.get("outcome") != rows["audit_outcome"]
        ):
            raise ReviewGatewayError("audit row is not bound to its append-only journal event")
        if (
            governance_event.get("decision_id") != decision.get("decision_id")
            or governance_event.get("review_id") != review_id
            or governance_event.get("decision") != rows["decision"]
            or governance_event.get("governance_actor") != decision.get("governance_actor")
        ):
            raise ReviewGatewayError("governance row is not bound to its append-only journal event")
        accepted = (
            rows["audit_outcome"] == "COMPLETE"
            and rows["decision"] == "ACCEPTED_AS_REVIEW"
            and decision.get("claim_promotion") == "NOT_PERMITTED"
        )
        return {
            "schema": "imia.irrl.review-disposition.v1",
            "review_id": review_id,
            "claim_id": report.get("claim_id"),
            "campaign_id": report.get("campaign_id"),
            "dossier_revision": rows["dossier_revision"],
            "dossier_digest": rows["dossier_digest"],
            "report": report,
            "report_digest": report_digest,
            "reviewer_id": rows["reviewer_id"],
            "auditor_id": rows["auditor_id"],
            "audit_outcome": rows["audit_outcome"],
            "governance_actor": decision.get("governance_actor"),
            "governance_decision": rows["decision"],
            "review_accepted": accepted,
            "claim_promotion": "NOT_PERMITTED",
            "event_chain_valid": True,
            "identity_authenticated": False,
            "organizational_independence_authenticated": False,
        }
