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

from .evidence import EvidenceRecord
from .proof_registry import ProofRegistry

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
            db.execute("""
                CREATE TABLE IF NOT EXISTS irrl_evidence_outbox (
                    report_id TEXT PRIMARY KEY,
                    claim_id TEXT NOT NULL,
                    evidence_json TEXT NOT NULL,
                    state TEXT NOT NULL CHECK(state IN ('PENDING','COMPLETE','FAILED')),
                    attempts INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_error TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY(report_id) REFERENCES irrl_reports(report_id)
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
                          scope: tuple[str, ...], expires_at: str | None = None) -> dict[str, Any]:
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
            "created_at": _now(),
        }
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute("INSERT INTO irrl_invitations VALUES (?,?,?)",
                           (invitation_id, _canonical(payload), "OPEN"))
                self._append_event(db, "INVITATION_CREATED", payload, f"invite:{invitation_id}")
            except sqlite3.IntegrityError as exc:
                raise ReviewGatewayError("invitation ID already exists") from exc
        return payload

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
                evidence_payload = {
                    "evidence_id": f"irrl-review:{report_id}",
                    "source_id": f"irrl-review:{review_id}",
                    "locator": f"sqlite://{Path(self.database).name}#report={report_id}",
                    "evidence_type": "independent_review_report",
                    "collected_at": payload["submitted_at"],
                    "method": "irrl_gateway_submission_v1",
                    "description": "Researcher-submitted review report; not a claim assessment.",
                    "metadata": {
                        "report_id": report_id, "report_digest": report_digest,
                        "review_id": review_id, "dossier_revision": dossier_revision,
                        "dossier_digest": dossier_digest, "assessment": "UNASSESSED_BY_GATEWAY",
                    },
                }
                now = _now()
                db.execute(
                    """INSERT INTO irrl_evidence_outbox
                       (report_id,claim_id,evidence_json,state,created_at,updated_at)
                       VALUES (?,?,?,'PENDING',?,?)""",
                    (report_id, invitation["claim_id"], _canonical(evidence_payload), now, now),
                )
                self._append_event(db, "REPORT_SUBMITTED", {
                    "report_id": report_id, "review_id": review_id,
                    "report_digest": report_digest, "dossier_revision": dossier_revision,
                    "evidence_link_state": "PENDING",
                }, f"report:{report_id}")
            except sqlite3.IntegrityError as exc:
                raise ReviewGatewayError("report ID or review submission already exists") from exc

        # Process the durable outbox. If this fails, the report and pending
        # operation remain committed and can be retried after restart.
        link_result = self.reconcile_evidence_links(report_id=report_id)
        current_claim = next(
            item for item in self.proof_registry.claims if item.id == invitation["claim_id"]
        )
        return {"report": payload, "report_digest": report_digest,
                "review_evidence_id": f"irrl-review:{report_id}",
                "claim_status": current_claim.status,
                "claim_status_changed": False,
                "evidence_link_state": link_result["results"][0]["state"]}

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


    def reconcile_evidence_links(self, *, report_id: str | None = None,
                                 max_items: int = 100) -> dict[str, Any]:
        """Idempotently apply pending report-evidence links from the durable outbox.

        The SQLite outbox is committed with the report. Registry snapshots remain
        caller-persisted; reconciliation is safe to retry after a process restart.
        """
        if max_items < 1:
            raise ReviewGatewayError("max_items must be positive")
        with self._connect() as db:
            if report_id is None:
                rows = db.execute(
                    """SELECT * FROM irrl_evidence_outbox
                       WHERE state = 'PENDING' ORDER BY created_at LIMIT ?""",
                    (max_items,),
                ).fetchall()
            else:
                rows = db.execute(
                    "SELECT * FROM irrl_evidence_outbox WHERE report_id=? AND state='PENDING'",
                    (report_id,),
                ).fetchall()
        results = []
        for row in rows:
            evidence = EvidenceRecord(**json.loads(row["evidence_json"]))
            claim_id = row["claim_id"]
            claims = list(self.proof_registry.claims)
            registered_new = False
            try:
                claim = next((item for item in claims if item.id == claim_id), None)
                if claim is None:
                    raise ReviewGatewayError(f"claim missing during evidence-link reconciliation: {claim_id}")
                registered = self.evidence_registry.evidence.get(evidence.evidence_id)
                if registered is None:
                    self.evidence_registry.register_evidence(evidence)
                    registered_new = True
                elif registered.digest() != evidence.digest():
                    raise ReviewGatewayError(
                        f"evidence ID collision during reconciliation: {evidence.evidence_id}"
                    )
                if evidence.evidence_id not in claim.evidence_ids:
                    updated = replace(
                        claim,
                        evidence_ids=tuple(sorted(set(claim.evidence_ids) | {evidence.evidence_id})),
                        provenance=tuple(sorted(set(claim.provenance) | {f"irrl-review:{row['report_id']}"})),
                    )
                    self.proof_registry.claims = [
                        updated if item.id == claim_id else item for item in claims
                    ]
                errors = self.proof_registry.validate()
                if errors:
                    self.proof_registry.claims = claims
                    if registered_new:
                        self.evidence_registry.evidence.pop(evidence.evidence_id, None)
                    raise ReviewGatewayError(
                        "claim registry invalid during evidence-link reconciliation: "
                        + "; ".join(errors)
                    )
                with self._connect() as db:
                    db.execute("BEGIN IMMEDIATE")
                    db.execute(
                        """UPDATE irrl_evidence_outbox
                           SET state='COMPLETE', attempts=attempts+1, updated_at=?, last_error=''
                           WHERE report_id=?""",
                        (_now(), row["report_id"]),
                    )
                    self._append_event(
                        db, "REPORT_EVIDENCE_LINKED",
                        {"report_id": row["report_id"], "evidence_id": evidence.evidence_id},
                        f"evidence-linked:{row['report_id']}",
                    )
                results.append({"report_id": row["report_id"], "state": "COMPLETE"})
            except Exception as exc:
                self.proof_registry.claims = claims
                if registered_new:
                    self.evidence_registry.evidence.pop(evidence.evidence_id, None)
                with self._connect() as db:
                    db.execute("BEGIN IMMEDIATE")
                    db.execute(
                        """UPDATE irrl_evidence_outbox
                           SET state='PENDING', attempts=attempts+1, updated_at=?, last_error=?
                           WHERE report_id=?""",
                        (_now(), str(exc)[:2000], row["report_id"]),
                    )
                results.append({"report_id": row["report_id"], "state": "PENDING",
                                "error": str(exc)})
                if report_id is not None:
                    raise
        return {"processed": len(results), "results": results}

    def evidence_outbox_status(self, report_id: str) -> dict[str, Any]:
        """Return retry metadata for one report's evidence-link operation."""
        with self._connect() as db:
            row = db.execute(
                "SELECT report_id,state,attempts,created_at,updated_at,last_error "
                "FROM irrl_evidence_outbox WHERE report_id=?", (report_id,)
            ).fetchone()
        if row is None:
            raise KeyError(report_id)
        return dict(row)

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
