"""Federated scientific governance primitives.

Verifies institution-scoped HMAC attestations against locally provisioned trust
records. HMAC is shared-secret proof, not a public-key identity system.
"""
import hashlib
import hmac
import json
from datetime import datetime, timezone
from .integration_acceptance import digest


class FederationError(ValueError):
    """Invalid federation record or policy."""


class FederationRegistry:
    """In-memory trust policy and signed evidence-exchange registry."""

    def __init__(self, *, trusted_institutions=None, minimum_approvals=2):
        if not isinstance(minimum_approvals, int) or minimum_approvals < 1:
            raise FederationError("minimum_approvals must be a positive integer")
        self.minimum_approvals = minimum_approvals
        self.institutions, self.attestations, self.conflicts = {}, [], set()
        for institution, config in (trusted_institutions or {}).items():
            self.register_institution(institution, config.get("key"),
                config.get("roles", ("reviewer",)), config.get("enabled", True))

    @staticmethod
    def _canonical(value):
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          allow_nan=False).encode("utf-8")

    @staticmethod
    def _aware_timestamp(value):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (AttributeError, TypeError, ValueError):
            raise FederationError("timestamp must be an ISO-8601 string")
        if parsed.tzinfo is None:
            raise FederationError("timestamp must include a timezone")
        return parsed.astimezone(timezone.utc)

    def register_institution(self, institution, key, roles=("reviewer",), enabled=True):
        if not isinstance(institution, str) or not institution.strip():
            raise FederationError("institution identifier required")
        if not isinstance(key, bytes) or len(key) < 32:
            raise FederationError("institution key must contain at least 32 bytes")
        roles = frozenset(roles)
        if not roles or any(not isinstance(role, str) or not role for role in roles):
            raise FederationError("at least one valid role is required")
        old = self.institutions.get(institution)
        fingerprint = hashlib.sha256(key).hexdigest()
        version = 1 if old is None else old["key_version"] + (old["fingerprint"] != fingerprint)
        self.institutions[institution] = {"key": key, "fingerprint": fingerprint,
            "key_version": version, "roles": roles, "enabled": bool(enabled)}
        return {"institution": institution, "key_version": version, "fingerprint": fingerprint}

    def disclose_conflict(self, institution, claim_id):
        if institution not in self.institutions:
            raise FederationError("unknown institution")
        self.conflicts.add((institution, str(claim_id)))

    def revoke_institution(self, institution):
        if institution not in self.institutions:
            raise FederationError("unknown institution")
        self.institutions[institution]["enabled"] = False

    def _sign(self, payload, key):
        return hmac.new(key, self._canonical(payload), hashlib.sha256).hexdigest()

    def create_attestation(self, *, institution, reviewer, role, claim_id,
                           artifact_digest, evidence_digest, decision,
                           reproduction_id=None, issued_at=None):
        principal = self.institutions.get(institution)
        if not principal or not principal["enabled"]:
            raise PermissionError("institution is not trusted or is disabled")
        if role not in principal["roles"]:
            raise PermissionError("institution is not authorized for this role")
        if (institution, str(claim_id)) in self.conflicts:
            raise PermissionError("institution disclosed a conflict for this claim")
        if decision not in ("APPROVE", "REJECT", "REPRODUCED", "NOT_REPRODUCED"):
            raise FederationError("unsupported attestation decision")
        issued_at = issued_at or datetime.now(timezone.utc).isoformat()
        self._aware_timestamp(issued_at)
        if not reviewer or not claim_id or not artifact_digest or not evidence_digest:
            raise FederationError("reviewer, claim, artifact, and evidence digests required")
        payload = {"schema": "imia.federated-attestation.v1",
            "institution": institution, "key_version": principal["key_version"],
            "reviewer": reviewer, "role": role, "claim_id": str(claim_id),
            "artifact_digest": artifact_digest, "evidence_digest": evidence_digest,
            "decision": decision, "reproduction_id": reproduction_id, "issued_at": issued_at}
        return {"payload": payload, "signature": self._sign(payload, principal["key"])}

    def import_attestation(self, envelope, *, expected_claim=None,
                           expected_artifact_digest=None, now=None, max_age_seconds=31536000):
        if not isinstance(envelope, dict) or set(envelope) != {"payload", "signature"}:
            raise FederationError("attestation envelope shape invalid")
        payload, signature = envelope["payload"], envelope["signature"]
        if not isinstance(payload, dict) or payload.get("schema") != "imia.federated-attestation.v1":
            raise FederationError("unsupported attestation schema")
        institution = payload.get("institution")
        principal = self.institutions.get(institution)
        if not principal or not principal["enabled"]:
            raise PermissionError("unknown or disabled institution")
        if payload.get("key_version") != principal["key_version"]:
            raise PermissionError("institution key version is stale")
        if payload.get("role") not in principal["roles"]:
            raise PermissionError("institution role is not trusted")
        if (institution, str(payload.get("claim_id"))) in self.conflicts:
            raise PermissionError("conflicted institution cannot attest this claim")
        if not isinstance(signature, str) or not hmac.compare_digest(
            self._sign(payload, principal["key"]), signature):
            raise PermissionError("invalid institution signature")
        issued = self._aware_timestamp(payload.get("issued_at"))
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise FederationError("now must be timezone-aware")
        age = (current.astimezone(timezone.utc) - issued).total_seconds()
        if age < 0 or age > max_age_seconds:
            raise FederationError("attestation is future-dated or expired")
        if expected_claim is not None and str(expected_claim) != payload.get("claim_id"):
            raise FederationError("claim identifier mismatch")
        if expected_artifact_digest is not None and expected_artifact_digest != payload.get("artifact_digest"):
            raise FederationError("artifact digest mismatch")
        fingerprint = digest(envelope)
        if any(item["envelope_digest"] == fingerprint for item in self.attestations):
            raise FederationError("duplicate attestation rejected")
        self.attestations.append({"envelope": envelope, "envelope_digest": fingerprint})
        return {"accepted": True, "institution": institution,
                "claim_id": payload["claim_id"], "envelope_digest": fingerprint}

    def exchange_bundle(self, claim_id):
        claim_id = str(claim_id)
        records = [item["envelope"] for item in self.attestations
                   if item["envelope"]["payload"]["claim_id"] == claim_id]
        bundle = {"schema": "imia.evidence-exchange.v1", "claim_id": claim_id,
                  "attestations": records}
        return {**bundle, "bundle_digest": digest(bundle)}

    def resolve_claim(self, claim_id, artifact_digest):
        claim_id = str(claim_id)
        relevant = [item["envelope"]["payload"] for item in self.attestations
                    if item["envelope"]["payload"]["claim_id"] == claim_id
                    and item["envelope"]["payload"]["artifact_digest"] == artifact_digest]
        by_institution = {}
        for record in relevant:
            by_institution.setdefault(record["institution"], set()).add(record["decision"])
        approvals = [i for i, decisions in by_institution.items() if decisions == {"APPROVE"}]
        rejections = [i for i, decisions in by_institution.items() if decisions == {"REJECT"}]
        if any(len(decisions) > 1 for decisions in by_institution.values()):
            status = "CONFLICTING_INSTITUTIONAL_DECISIONS"
        elif len(approvals) >= self.minimum_approvals and not rejections:
            status = "FEDERATED_APPROVAL_THRESHOLD_MET"
        elif len(rejections) >= self.minimum_approvals and not approvals:
            status = "FEDERATED_REJECTION_THRESHOLD_MET"
        elif approvals and rejections:
            status = "CROSS_INSTITUTION_DISAGREEMENT"
        else:
            status = "INSUFFICIENT_INDEPENDENT_REVIEWS"
        return {"claim_id": claim_id, "artifact_digest": artifact_digest, "status": status,
            "approval_institutions": sorted(approvals), "rejection_institutions": sorted(rejections),
            "independent_institution_count": len(by_institution),
            "minimum_approvals": self.minimum_approvals,
            "scientific_validity_established": False}

    def verify_exchange_bundle(self, bundle):
        if not isinstance(bundle, dict) or bundle.get("schema") != "imia.evidence-exchange.v1":
            raise FederationError("unsupported exchange bundle")
        expected = digest({k: v for k, v in bundle.items() if k != "bundle_digest"})
        if not hmac.compare_digest(str(bundle.get("bundle_digest", "")), expected):
            raise FederationError("exchange bundle digest mismatch")
        return {"valid": True, "claim_id": str(bundle["claim_id"]),
                "attestation_count": len(bundle.get("attestations", [])), "bundle_digest": expected}
