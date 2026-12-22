"""Signed governance, mandatory review enforcement, and hash-chained audit.

HMAC proves possession of a provisioned shared secret, not real-world identity.
The local SQLite hash chain is tamper-evident, not immutable against a privileged
database administrator or replacement of the entire database.
"""
import hashlib
import hmac
import json
from datetime import datetime, timezone
from .integration_acceptance import digest
from .dependency_gate import assess
from .evidence_registry import assess_evidence


class GovernanceAuthority:
    GENESIS = "0" * 64

    def __init__(self, registry, lifecycle, principals):
        self.registry, self.lifecycle = registry, lifecycle
        self.principals = {}
        for actor, item in principals.items():
            key, roles = item.get("key"), item.get("roles", ())
            if not isinstance(actor, str) or not actor.strip():
                raise ValueError("principal identifier required")
            if not isinstance(key, bytes) or len(key) < 32:
                raise ValueError("principal key must contain at least 32 bytes")
            self.principals[actor] = {"key": key, "roles": frozenset(roles)}
        self.db = registry.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS governance_attestations (
            id INTEGER PRIMARY KEY AUTOINCREMENT, actor TEXT NOT NULL,
            role TEXT NOT NULL, node TEXT NOT NULL, version INTEGER NOT NULL,
            artifact_digest TEXT NOT NULL, evidence_digest TEXT NOT NULL,
            decision TEXT NOT NULL, rationale TEXT NOT NULL, issued_at TEXT NOT NULL,
            signature TEXT NOT NULL, payload_digest TEXT NOT NULL,
            UNIQUE(actor,node,version,decision,payload_digest));
        CREATE TABLE IF NOT EXISTS governance_audit (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, event TEXT NOT NULL,
            actor TEXT NOT NULL, node TEXT NOT NULL, version INTEGER NOT NULL,
            payload_digest TEXT NOT NULL, created_at TEXT NOT NULL,
            previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS governance_audit_no_update
        BEFORE UPDATE ON governance_audit BEGIN
            SELECT RAISE(ABORT, 'governance audit is append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS governance_audit_no_delete
        BEFORE DELETE ON governance_audit BEGIN
            SELECT RAISE(ABORT, 'governance audit is append-only');
        END;
        """)
        self.db.commit()
        # Once this service is installed, legacy unsigned review calls are blocked.
        self.registry.require_signed_reviews = True

    @staticmethod
    def payload(*, actor, role, node, version, artifact_digest,
                evidence_digest, decision, rationale, issued_at):
        return {"actor": actor, "role": role, "node": node, "version": version,
                "artifact_digest": artifact_digest, "evidence_digest": evidence_digest,
                "decision": decision, "rationale": rationale, "issued_at": issued_at}

    @staticmethod
    def signature(payload, key):
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                         allow_nan=False).encode("utf-8")
        return hmac.new(key, raw, hashlib.sha256).hexdigest()

    @staticmethod
    def _audit_hash(record):
        raw = json.dumps(record, sort_keys=True, separators=(",", ":"),
                         allow_nan=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def _append_audit(self, event, actor, node, version, payload_digest, created_at):
        row = self.db.execute(
            "SELECT record_hash FROM governance_audit ORDER BY seq DESC LIMIT 1").fetchone()
        previous = row[0] if row else self.GENESIS
        record = {"event": event, "actor": actor, "node": node, "version": version,
                  "payload_digest": payload_digest, "created_at": created_at,
                  "previous_hash": previous}
        record_hash = self._audit_hash(record)
        self.db.execute("""INSERT INTO governance_audit
            (event,actor,node,version,payload_digest,created_at,previous_hash,record_hash)
            VALUES(?,?,?,?,?,?,?,?)""",
            (event, actor, node, version, payload_digest, created_at, previous, record_hash))
        return record_hash

    def verify_audit(self):
        previous, count = self.GENESIS, 0
        rows = self.db.execute("""SELECT event,actor,node,version,payload_digest,
            created_at,previous_hash,record_hash FROM governance_audit ORDER BY seq""")
        for event, actor, node, version, payload_digest, created_at, prev, stored in rows:
            record = {"event": event, "actor": actor, "node": node, "version": version,
                      "payload_digest": payload_digest, "created_at": created_at,
                      "previous_hash": prev}
            if prev != previous or not hmac.compare_digest(self._audit_hash(record), stored):
                return {"valid": False, "records_checked": count, "failed_sequence": count + 1}
            previous, count = stored, count + 1
        return {"valid": True, "records_checked": count, "head_hash": previous}

    def record_review(self, *, actor, role, node, version, artifact_digest,
                      evidence_digest, decision, rationale, issued_at, signature,
                      now=None):
        principal = self.principals.get(actor)
        if principal is None or role not in principal["roles"]:
            raise PermissionError("unknown principal or unauthorized role")
        if decision not in ("APPROVE", "REJECT"):
            raise ValueError("decision must be APPROVE or REJECT")
        if not isinstance(rationale, str) or not rationale.strip():
            raise ValueError("review rationale required")
        try:
            issued = datetime.fromisoformat(issued_at.replace("Z", "+00:00"))
            current = now or datetime.now(timezone.utc)
            if issued.tzinfo is None or current.tzinfo is None:
                raise ValueError
        except (AttributeError, TypeError, ValueError):
            raise ValueError("aware issued_at and now timestamps required")
        if issued > current:
            raise ValueError("future-dated attestation")
        snapshot = self.registry.snapshot()
        if node not in snapshot:
            raise ValueError("unknown node")
        entry = snapshot[node]
        if entry["version"] != version or digest(entry["artifact"]) != artifact_digest:
            raise ValueError("artifact version/digest is not current")
        revision, manifest = self.lifecycle._latest(node, version)
        if not manifest:
            raise ValueError("evidence manifest required")
        if manifest.get("review", {}).get("reviewer") != actor:
            raise PermissionError("attesting actor must match declared evidence reviewer")
        expected_evidence = digest(manifest.get("reproductions"))
        if evidence_digest != expected_evidence:
            raise ValueError("evidence digest mismatch")
        evidence_check = assess_evidence(manifest, entry["artifact"], version,
            now=current, authorized_reviewers=self.lifecycle.reviewers)
        if evidence_check["status"] != "METADATA_REQUIREMENTS_MET":
            raise ValueError("evidence metadata invalid or expired")
        payload = self.payload(actor=actor, role=role, node=node, version=version,
            artifact_digest=artifact_digest, evidence_digest=evidence_digest,
            decision=decision, rationale=rationale, issued_at=issued_at)
        expected = self.signature(payload, principal["key"])
        if not isinstance(signature, str) or not hmac.compare_digest(signature, expected):
            raise PermissionError("invalid governance signature")
        payload_digest = digest(payload)
        created_at = current.astimezone(timezone.utc).isoformat()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            live = self.registry._snapshot()
            if (node not in live or live[node]["version"] != version or
                digest(live[node]["artifact"]) != artifact_digest):
                raise ValueError("artifact changed during authorization")
            if self.db.execute("""SELECT 1 FROM governance_attestations
                WHERE actor=? AND node=? AND version=? AND decision=? AND payload_digest=?""",
                (actor, node, version, decision, payload_digest)).fetchone():
                raise PermissionError("attestation replay rejected")
            if decision == "APPROVE":
                if live[node]["stale"] or any(live[n]["stale"]
                    for n in self.registry._closure(live, node)):
                    raise ValueError("stale dependency requires a new version")
                candidate = {k: dict(v) for k, v in live.items()}
                candidate[node]["review"] = "approved"
                if assess(candidate, node)["status"] != "ELIGIBLE_FOR_HUMAN_REVIEW":
                    raise ValueError("dependency gate blocked")
            self.db.execute("""INSERT INTO governance_attestations
                (actor,role,node,version,artifact_digest,evidence_digest,decision,
                 rationale,issued_at,signature,payload_digest)
                 VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (actor, role, node, version, artifact_digest, evidence_digest,
                 decision, rationale, issued_at, signature, payload_digest))
            self.db.execute("UPDATE heads SET review=? WHERE node=?",
                ("approved" if decision == "APPROVE" else "pending", node))
            self.registry._event("SIGNED_REVIEW_RECORDED", node,
                {"actor": actor, "role": role, "version": version,
                 "decision": decision, "payload_digest": payload_digest})
            if decision == "REJECT":
                self.registry._invalidate(node, live)
            self._append_audit("SIGNED_REVIEW_" + decision, actor, node,
                               version, payload_digest, created_at)
        return {"status": "RECORDED", "node": node, "version": version,
                "actor": actor, "role": role, "decision": decision,
                "evidence_revision": revision, "payload_digest": payload_digest,
                "identity_provider_verified": False}

    def history(self, node):
        rows = self.db.execute("""SELECT actor,role,version,artifact_digest,
            evidence_digest,decision,rationale,issued_at,payload_digest
            FROM governance_attestations WHERE node=? ORDER BY id""", (node,))
        return [{"actor": a, "role": r, "version": v, "artifact_digest": ad,
                 "evidence_digest": ed, "decision": d, "rationale": why,
                 "issued_at": ts, "payload_digest": pd}
                for a,r,v,ad,ed,d,why,ts,pd in rows]

    def audit_history(self):
        return [{"seq": s, "event": e, "actor": a, "node": n, "version": v,
                 "payload_digest": p, "created_at": t, "previous_hash": prev,
                 "record_hash": rh}
                for s,e,a,n,v,p,t,prev,rh in self.db.execute(
                    "SELECT seq,event,actor,node,version,payload_digest,created_at,previous_hash,record_hash FROM governance_audit ORDER BY seq")]
