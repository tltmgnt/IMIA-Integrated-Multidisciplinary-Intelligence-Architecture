"""LLM-assisted external authorization gateway (IMIA Milestone 207).

The language model is advisory only. Authorization requires an external
authority registry, a trusted signature verifier, and replay protection.
"""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Callable

from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS

_SHA = re.compile(r"^[0-9a-f]{64}$")
_DECISIONS = frozenset({"AUTHORIZE_GAP_CLOSURE", "REJECT", "INCONCLUSIVE"})
_SCOPES = frozenset({"RESEARCH_GAP_CLOSURE"})
_ROLES = frozenset({"EXTERNAL_REVIEWER", "CERTIFICATION_AUTHORITY"})


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def sha256(value):
    return hashlib.sha256(value).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _digest(value, name):
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")


def _utc(value, name):
    _required(value, name)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(name + " must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(name + " must include a timezone")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class ExternalAuthorizationDecision:
    decision_id: str
    problem_id: str
    gap_id: str
    package_sha256: str
    evidence_sha256: str
    decision: str
    authority_id: str
    organization_id: str
    role: str
    scope: str
    issued_at_utc: str
    expires_at_utc: str
    nonce: str
    key_id: str
    rationale_sha256: str
    signature: str

    def unsigned_payload(self):
        return {k: v for k, v in asdict(self).items() if k != "signature"}

    def validate_shape(self):
        for name in ("decision_id", "gap_id", "authority_id", "organization_id",
                     "role", "scope", "nonce", "key_id", "signature"):
            _required(getattr(self, name), name)
        if self.problem_id not in OPEN_PROBLEM_IDS:
            raise ValueError("authorization must reference a canonical open problem")
        if self.decision not in _DECISIONS:
            raise ValueError("unsupported authorization decision")
        if self.role not in _ROLES or self.scope not in _SCOPES:
            raise ValueError("unsupported authority role or scope")
        for name in ("package_sha256", "evidence_sha256", "rationale_sha256"):
            _digest(getattr(self, name), name)
        issued, expires = _utc(self.issued_at_utc, "issued_at_utc"), _utc(self.expires_at_utc, "expires_at_utc")
        if expires <= issued:
            raise ValueError("authorization expiry must follow issue time")

    @property
    def decision_sha256(self):
        self.validate_shape()
        return sha256(canonical_bytes(asdict(self)))


@dataclass(frozen=True)
class AuthorityRecord:
    authority_id: str
    organization_id: str
    key_id: str
    role: str
    scopes: tuple[str, ...]
    active: bool
    qualified: bool
    revoked: bool = False


@dataclass(frozen=True)
class LLMReviewAdvisory:
    """Non-authoritative model output; cannot be converted into a signature."""
    package_sha256: str
    evidence_sha256: str
    recommendation: str
    missing_items: tuple[str, ...]
    concerns: tuple[str, ...]
    model_id: str
    advisory_only: bool = True
    authorization_granted: bool = False

    def validate(self):
        _digest(self.package_sha256, "package_sha256")
        _digest(self.evidence_sha256, "evidence_sha256")
        _required(self.recommendation, "recommendation")
        _required(self.model_id, "model_id")
        if not self.advisory_only or self.authorization_granted:
            raise ValueError("LLM output must remain advisory and non-authorizing")
        if any(not isinstance(x, str) or not x.strip() for x in self.missing_items + self.concerns):
            raise ValueError("advisory findings must be non-empty strings")


@dataclass(frozen=True)
class AuthorizationVerification:
    accepted: bool
    decision_id: str
    decision_sha256: str
    blockers: tuple[str, ...]
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def create_llm_review_advisory(*, package_sha256, evidence_sha256,
                               recommendation, missing_items=(), concerns=(),
                               model_id):
    advisory = LLMReviewAdvisory(package_sha256, evidence_sha256,
        recommendation, tuple(missing_items), tuple(concerns), model_id)
    advisory.validate()
    return advisory


def verify_external_authorization(
    decision: ExternalAuthorizationDecision,
    *,
    expected_problem_id: str,
    expected_gap_id: str,
    expected_package_sha256: str,
    expected_evidence_sha256: str,
    authority_lookup: Callable[[str], AuthorityRecord | None],
    trusted_signature_verifier: Callable[[str, bytes, str], bool],
    consume_nonce: Callable[[str, str], bool],
    now_utc: str | None = None,
) -> AuthorizationVerification:
    """Fail-closed verification; consume_nonce must atomically reject replays."""
    blockers = []
    if not isinstance(decision, ExternalAuthorizationDecision):
        raise ValueError("ExternalAuthorizationDecision required")
    decision.validate_shape()
    for name, value in (("expected_package_sha256", expected_package_sha256),
                        ("expected_evidence_sha256", expected_evidence_sha256)):
        _digest(value, name)
    if decision.problem_id != expected_problem_id:
        blockers.append("PROBLEM_BINDING_MISMATCH")
    if decision.gap_id != expected_gap_id:
        blockers.append("GAP_BINDING_MISMATCH")
    if decision.package_sha256 != expected_package_sha256:
        blockers.append("PACKAGE_DIGEST_MISMATCH")
    if decision.evidence_sha256 != expected_evidence_sha256:
        blockers.append("EVIDENCE_DIGEST_MISMATCH")
    if decision.decision != "AUTHORIZE_GAP_CLOSURE":
        blockers.append("AUTHORITY_DID_NOT_AUTHORIZE_CLOSURE")
    now = _utc(now_utc, "now_utc") if now_utc else datetime.now(timezone.utc)
    issued, expires = _utc(decision.issued_at_utc, "issued_at_utc"), _utc(decision.expires_at_utc, "expires_at_utc")
    if issued > now:
        blockers.append("AUTHORIZATION_NOT_YET_VALID")
    if expires <= now:
        blockers.append("AUTHORIZATION_EXPIRED")
    try:
        authority = authority_lookup(decision.authority_id)
    except Exception:
        authority = None
        blockers.append("AUTHORITY_REGISTRY_UNAVAILABLE")
    if authority is None:
        if "AUTHORITY_REGISTRY_UNAVAILABLE" not in blockers:
            blockers.append("AUTHORITY_NOT_REGISTERED")
    elif not isinstance(authority, AuthorityRecord):
        blockers.append("AUTHORITY_REGISTRY_RECORD_INVALID")
    else:
        if authority.authority_id != decision.authority_id:
            blockers.append("AUTHORITY_IDENTITY_MISMATCH")
        if authority.organization_id != decision.organization_id:
            blockers.append("AUTHORITY_ORGANIZATION_MISMATCH")
        if authority.key_id != decision.key_id:
            blockers.append("AUTHORITY_KEY_MISMATCH")
        if authority.role != decision.role or authority.role not in _ROLES:
            blockers.append("AUTHORITY_ROLE_NOT_PERMITTED")
        if decision.scope not in authority.scopes:
            blockers.append("AUTHORITY_SCOPE_NOT_PERMITTED")
        if not authority.active or not authority.qualified or authority.revoked:
            blockers.append("AUTHORITY_INACTIVE_UNQUALIFIED_OR_REVOKED")
    try:
        signature_ok = bool(trusted_signature_verifier(
            decision.key_id, canonical_bytes(decision.unsigned_payload()), decision.signature))
    except Exception:
        signature_ok = False
    if not signature_ok:
        blockers.append("SIGNATURE_INVALID")
    # Consume nonce only after signature and identity checks; backend operation must be atomic.
    if signature_ok and isinstance(authority, AuthorityRecord) and not blockers:
        try:
            if not consume_nonce(decision.authority_id, decision.nonce):
                blockers.append("NONCE_REPLAYED_OR_UNAVAILABLE")
        except Exception:
            blockers.append("REPLAY_PROTECTION_UNAVAILABLE")
    accepted = not blockers
    return AuthorizationVerification(accepted, decision.decision_id,
        decision.decision_sha256, tuple(blockers))


def make_gap_closure_verifier(
    decisions_by_digest: dict[str, ExternalAuthorizationDecision],
    *,
    expected_problem_id: str,
    expected_package_sha256: str,
    expected_evidence_sha256_by_gap: dict[str, str],
    authority_lookup,
    trusted_signature_verifier,
    consume_nonce,
    now_utc: str | None = None,
):
    """Adapter for Milestone 206's (gap_id, authorization_digest) callback."""
    def callback(gap_id: str, authorization_digest: str) -> bool:
        decision = decisions_by_digest.get(authorization_digest)
        if decision is None or decision.decision_sha256 != authorization_digest:
            return False
        evidence_digest = expected_evidence_sha256_by_gap.get(gap_id)
        if evidence_digest is None:
            return False
        result = verify_external_authorization(
            decision, expected_problem_id=expected_problem_id,
            expected_gap_id=gap_id, expected_package_sha256=expected_package_sha256,
            expected_evidence_sha256=evidence_digest,
            authority_lookup=authority_lookup,
            trusted_signature_verifier=trusted_signature_verifier,
            consume_nonce=consume_nonce, now_utc=now_utc)
        return result.accepted
    return callback
