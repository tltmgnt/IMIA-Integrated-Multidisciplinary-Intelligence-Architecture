"""Version-bound signed governance attestations.

HMAC verifies possession of provisioned shared secrets, not real-world identity.
Keys must be provisioned and protected by the deployment environment.
"""
import hashlib
import hmac
import json
from datetime import datetime, timezone
from .integration_acceptance import digest
from .dependency_gate import assess
from .evidence_registry import assess_evidence


class GovernanceAuthority:
    def __init__(self, registry, lifecycle, principals):
        self.registry = registry
        self.lifecycle = lifecycle
        # actor -> {"key": bytes, "roles": iterable}; secrets are not persisted.
        self.principals = {}
        for actor, item in principals.items():
            key = item.get("key")
            roles = item.get("roles", ())
            if not isinstance(actor, str) or not actor.strip():
                raise ValueError("principal identifier required")
            if not isinstance(key, bytes) or len(key) < 32:
                raise ValueError("principal key must contain at least 32 bytes")
            self.principals[actor] = {"key": key, "roles": frozenset(roles)}
        self.db = registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS governance_attestations (
            id INTEGER PRIMARY KEY AUTOINCREMENT, actor TEXT NOT NULL,
            role TEXT NOT NULL, node TEXT NOT NULL, version INTEGER NOT NULL,
            artifact_digest TEXT NOT NULL, evidence_digest TEXT NOT NULL,
            decision TEXT NOT NULL, rationale TEXT NOT NULL, issued_at TEXT NOT NULL,
            signature TEXT NOT NULL, payload_digest TEXT NOT NULL,
            UNIQUE(actor,node,version,decision,payload_digest))""")
        self.db.commit()

    @staticmethod
    def payload(*, actor, role, node, version, artifact_digest,
                evidence_digest, decision, rationale, issued_at):
        return {"actor": actor, "role": role, "node": node, "version": version,
                "artifact_digest": artifact_digest, "evidence_digest": evidence_digest,
                "decision": decision, "rationale": rationale, "issued_at": issued_at}

    @staticmethod
    def signature(payload, key):
        """Return expected HMAC-SHA256; callers should sign outside the service."""
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                         allow_nan=False).encode("utf-8")
        return hmac.new(key, raw, hashlib.sha256).hexdigest()

    def record_review(self, *, actor, role, node, version, artifact_digest,
                      evidence_digest, decision, rationale, issued_at, signature,
                      now=None):
        """Verify signature and exact current pins, persist, then apply registry review."""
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
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            # Re-check pins under the write transaction to close the snapshot race.
            live = self.registry._snapshot()
            if (node not in live or live[node]["version"] != version or
                digest(live[node]["artifact"]) != artifact_digest):
                raise ValueError("artifact changed during authorization")
            self.db.execute("""INSERT INTO governance_attestations
                (actor,role,node,version,artifact_digest,evidence_digest,decision,
                 rationale,issued_at,signature,payload_digest)
                 VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (actor, role, node, version, artifact_digest, evidence_digest,
                 decision, rationale, issued_at, signature, payload_digest))
            # Apply the registry transition in this same SQLite transaction.
            self.db.execute("UPDATE heads SET review=? WHERE node=?",
                            ("approved" if decision == "APPROVE" else "pending", node))
            self.registry._event("SIGNED_REVIEW_RECORDED", node,
                {"actor": actor, "role": role, "version": version,
                 "decision": decision, "payload_digest": payload_digest})
            if decision == "REJECT":
                self.registry._invalidate(node, live)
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
