"""Institutional trust registry and reviewer federation (Milestone 208).

Pure policy and validation layer. Durable storage and cryptographic operations
are injected by the deployment; this module does not invent a trust root.
"""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Callable, Iterable

from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS

_SHA = re.compile(r"^[0-9a-f]{64}$")
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_ALLOWED_ROLES = frozenset({"EXTERNAL_REVIEWER", "CERTIFICATION_AUTHORITY"})
_ALLOWED_SCOPES = frozenset({"RESEARCH_GAP_CLOSURE", "MATHEMATICAL_REVIEW", "ADVERSARIAL_REVIEW"})
_EVENT_TYPES = frozenset({"ORGANIZATION_REGISTERED", "REVIEWER_REGISTERED",
    "KEY_REGISTERED", "KEY_ROTATED", "KEY_REVOKED", "REVIEWER_SUSPENDED",
    "REVIEWER_REINSTATED", "ORGANIZATION_SUSPENDED"})


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _id(value, name):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(name + " must be a safe non-empty identifier")


def _sha(value, name):
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")


def _utc(value, name):
    if not isinstance(value, str):
        raise ValueError(name + " must be ISO-8601")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(name + " must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(name + " must include a timezone")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class OrganizationRecord:
    organization_id: str
    display_name: str
    jurisdiction: str
    active: bool = True
    independent: bool = True

    def validate(self):
        _id(self.organization_id, "organization_id")
        for n in ("display_name", "jurisdiction"):
            if not isinstance(getattr(self, n), str) or not getattr(self, n).strip():
                raise ValueError(n + " is required")


@dataclass(frozen=True)
class ReviewerRecord:
    reviewer_id: str
    organization_id: str
    roles: tuple[str, ...]
    scopes: tuple[str, ...]
    credential_reference: str
    qualified: bool = True
    suspended: bool = False
    valid_from_utc: str = "2000-01-01T00:00:00Z"
    valid_until_utc: str = "2999-01-01T00:00:00Z"

    def validate(self):
        _id(self.reviewer_id, "reviewer_id")
        _id(self.organization_id, "organization_id")
        _id(self.credential_reference, "credential_reference")
        if not self.roles or not set(self.roles).issubset(_ALLOWED_ROLES):
            raise ValueError("reviewer roles are empty or unsupported")
        if not self.scopes or not set(self.scopes).issubset(_ALLOWED_SCOPES):
            raise ValueError("reviewer scopes are empty or unsupported")
        start, end = _utc(self.valid_from_utc, "valid_from_utc"), _utc(self.valid_until_utc, "valid_until_utc")
        if end <= start:
            raise ValueError("reviewer qualification interval is invalid")


@dataclass(frozen=True)
class SigningKeyRecord:
    key_id: str
    authority_id: str
    algorithm: str
    public_key_sha256: str
    status: str
    valid_from_utc: str
    valid_until_utc: str
    replaces_key_id: str = ""

    def validate(self):
        _id(self.key_id, "key_id")
        _id(self.authority_id, "authority_id")
        _id(self.algorithm, "algorithm")
        _sha(self.public_key_sha256, "public_key_sha256")
        if self.status not in {"ACTIVE", "REVOKED", "RETIRED"}:
            raise ValueError("unsupported signing-key status")
        start, end = _utc(self.valid_from_utc, "valid_from_utc"), _utc(self.valid_until_utc, "valid_until_utc")
        if end <= start:
            raise ValueError("signing-key validity interval is invalid")
        if self.replaces_key_id:
            _id(self.replaces_key_id, "replaces_key_id")


@dataclass(frozen=True)
class RegistrySnapshot:
    organizations: tuple[OrganizationRecord, ...] = ()
    reviewers: tuple[ReviewerRecord, ...] = ()
    keys: tuple[SigningKeyRecord, ...] = ()
    registry_version: int = 1

    def validate(self):
        if isinstance(self.registry_version, bool) or not isinstance(self.registry_version, int) or self.registry_version < 1:
            raise ValueError("registry_version must be a positive integer")
        for records, typ, attr in ((self.organizations, OrganizationRecord, "organization_id"),
                                   (self.reviewers, ReviewerRecord, "reviewer_id"),
                                   (self.keys, SigningKeyRecord, "key_id")):
            seen = set()
            for record in records:
                if not isinstance(record, typ):
                    raise ValueError("invalid registry record type")
                record.validate()
                key = getattr(record, attr)
                if key in seen:
                    raise ValueError("duplicate registry identifier: " + key)
                seen.add(key)
        orgs = {x.organization_id for x in self.organizations}
        for reviewer in self.reviewers:
            if reviewer.organization_id not in orgs:
                raise ValueError("reviewer organization is not registered")
        reviewers = {x.reviewer_id for x in self.reviewers}
        for key in self.keys:
            if key.authority_id not in reviewers:
                raise ValueError("signing key authority is not a registered reviewer")
            if key.replaces_key_id and key.replaces_key_id not in {x.key_id for x in self.keys}:
                raise ValueError("replacement key reference is unknown")
        return self

    def organization(self, organization_id):
        return next((x for x in self.organizations if x.organization_id == organization_id), None)

    def reviewer(self, reviewer_id):
        return next((x for x in self.reviewers if x.reviewer_id == reviewer_id), None)

    def key(self, key_id):
        return next((x for x in self.keys if x.key_id == key_id), None)


@dataclass(frozen=True)
class RegistryEvent:
    event_id: str
    sequence: int
    event_type: str
    subject_id: str
    payload_sha256: str
    previous_event_sha256: str
    occurred_at_utc: str
    event_sha256: str

    def unsigned_payload(self):
        return {k: v for k, v in asdict(self).items() if k != "event_sha256"}

    def validate(self):
        _id(self.event_id, "event_id")
        _id(self.subject_id, "subject_id")
        if self.event_type not in _EVENT_TYPES:
            raise ValueError("unsupported registry event type")
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int) or self.sequence < 1:
            raise ValueError("event sequence must be positive")
        _sha(self.payload_sha256, "payload_sha256")
        if self.sequence == 1:
            if self.previous_event_sha256 != "0" * 64:
                raise ValueError("first event must use genesis digest")
        else:
            _sha(self.previous_event_sha256, "previous_event_sha256")
        _utc(self.occurred_at_utc, "occurred_at_utc")
        _sha(self.event_sha256, "event_sha256")
        if self.event_sha256 != digest(self.unsigned_payload()):
            raise ValueError("registry event digest mismatch")


def create_registry_event(*, event_id, sequence, event_type, subject_id,
                          payload, previous_event_sha256, occurred_at_utc):
    row = RegistryEvent(event_id, sequence, event_type, subject_id, digest(payload),
                        previous_event_sha256, occurred_at_utc, "")
    row = RegistryEvent(**{**asdict(row), "event_sha256": digest(row.unsigned_payload())})
    row.validate()
    return row


@dataclass(frozen=True)
class ReviewerAuthorizationReceipt:
    receipt_id: str
    problem_id: str
    package_sha256: str
    evidence_sha256: str
    reviewer_id: str
    organization_id: str
    role: str
    scope: str
    key_id: str
    decision: str
    issued_at_utc: str
    expires_at_utc: str
    nonce: str
    signature: str

    def unsigned_payload(self):
        return {k: v for k, v in asdict(self).items() if k != "signature"}

    def validate(self):
        for n in ("receipt_id", "reviewer_id", "organization_id", "role",
                  "scope", "key_id", "decision", "nonce"):
            _id(getattr(self, n), n)
        if not isinstance(self.signature, str) or not self.signature.strip():
            raise ValueError("signature is required")
        if self.problem_id not in OPEN_PROBLEM_IDS:
            raise ValueError("receipt must bind a canonical open problem")
        _sha(self.package_sha256, "package_sha256")
        _sha(self.evidence_sha256, "evidence_sha256")
        if self.role not in _ALLOWED_ROLES or self.scope not in _ALLOWED_SCOPES:
            raise ValueError("unsupported role or scope")
        if self.decision not in {"APPROVE", "REJECT", "INCONCLUSIVE"}:
            raise ValueError("unsupported reviewer decision")
        if _utc(self.expires_at_utc, "expires_at_utc") <= _utc(self.issued_at_utc, "issued_at_utc"):
            raise ValueError("receipt expiry must follow issue time")

    @property
    def receipt_sha256(self):
        self.validate()
        return digest(asdict(self))


@dataclass(frozen=True)
class FederationAssessment:
    accepted: bool
    accepted_reviewer_ids: tuple[str, ...]
    accepted_organization_ids: tuple[str, ...]
    rejected_receipt_ids: tuple[str, ...]
    blockers: tuple[str, ...]
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def verify_reviewer_federation(
    receipts: Iterable[ReviewerAuthorizationReceipt],
    *,
    registry: RegistrySnapshot,
    expected_problem_id: str,
    expected_package_sha256: str,
    expected_evidence_sha256: str,
    required_scope: str,
    minimum_independent_organizations: int,
    trusted_signature_verifier: Callable[[str, bytes, str], bool],
    consume_nonce: Callable[[str, str], bool],
    now_utc: str,
) -> FederationAssessment:
    registry.validate()
    if expected_problem_id not in OPEN_PROBLEM_IDS:
        raise ValueError("expected problem must be canonical and open")
    _sha(expected_package_sha256, "expected_package_sha256")
    _sha(expected_evidence_sha256, "expected_evidence_sha256")
    if required_scope not in _ALLOWED_SCOPES:
        raise ValueError("unsupported required scope")
    if isinstance(minimum_independent_organizations, bool) or not isinstance(minimum_independent_organizations, int) or minimum_independent_organizations < 1:
        raise ValueError("minimum_independent_organizations must be positive")
    now = _utc(now_utc, "now_utc")
    accepted_reviewers, accepted_orgs, rejected, blockers, seen_receipts, seen_reviewers = set(), set(), [], [], set(), set()
    rows = tuple(receipts)
    for receipt in rows:
        try:
            if not isinstance(receipt, ReviewerAuthorizationReceipt):
                raise ValueError("receipt type invalid")
            receipt.validate()
            if receipt.receipt_id in seen_receipts:
                raise ValueError("duplicate receipt")
            seen_receipts.add(receipt.receipt_id)
            if receipt.reviewer_id in seen_reviewers:
                raise ValueError("duplicate reviewer")
            seen_reviewers.add(receipt.reviewer_id)
            if receipt.problem_id != expected_problem_id or receipt.package_sha256 != expected_package_sha256 or receipt.evidence_sha256 != expected_evidence_sha256:
                raise ValueError("receipt package binding mismatch")
            if receipt.scope != required_scope:
                raise ValueError("receipt scope mismatch")
            reviewer, org, key = registry.reviewer(receipt.reviewer_id), registry.organization(receipt.organization_id), registry.key(receipt.key_id)
            if reviewer is None or org is None or key is None:
                raise ValueError("reviewer, organization, or key is not registered")
            if reviewer.organization_id != org.organization_id or not org.active or not org.independent:
                raise ValueError("organization is inactive, mismatched, or not independent")
            if not reviewer.qualified or reviewer.suspended or receipt.role not in reviewer.roles or receipt.scope not in reviewer.scopes:
                raise ValueError("reviewer is unqualified, suspended, or outside assigned role/scope")
            if not (_utc(reviewer.valid_from_utc, "reviewer.valid_from") <= now < _utc(reviewer.valid_until_utc, "reviewer.valid_until")):
                raise ValueError("reviewer qualification is not currently valid")
            if key.authority_id != reviewer.reviewer_id or key.status != "ACTIVE":
                raise ValueError("signing key is not active for reviewer")
            if not (_utc(key.valid_from_utc, "key.valid_from") <= now < _utc(key.valid_until_utc, "key.valid_until")):
                raise ValueError("signing key is outside validity interval")
            if receipt.issued_at_utc and (_utc(receipt.issued_at_utc, "issued_at_utc") > now or _utc(receipt.expires_at_utc, "expires_at_utc") <= now):
                raise ValueError("receipt is not currently valid")
            if not trusted_signature_verifier(receipt.key_id, canonical_bytes(receipt.unsigned_payload()), receipt.signature):
                raise ValueError("signature invalid")
            if not consume_nonce(receipt.reviewer_id, receipt.nonce):
                raise ValueError("nonce replayed or replay store unavailable")
            if receipt.decision != "APPROVE":
                raise ValueError("reviewer did not approve")
            accepted_reviewers.add(reviewer.reviewer_id)
            accepted_orgs.add(org.organization_id)
        except Exception as exc:
            rejected.append(getattr(receipt, "receipt_id", "INVALID_RECEIPT"))
            blockers.append(str(exc))
    accepted = len(accepted_orgs) >= minimum_independent_organizations and not rejected
    if len(accepted_orgs) < minimum_independent_organizations:
        blockers.append("INSUFFICIENT_INDEPENDENT_ORGANIZATIONS")
    report = {"accepted": accepted, "reviewers": sorted(accepted_reviewers),
              "organizations": sorted(accepted_orgs), "rejected": rejected,
              "blockers": blockers, "problem_id": expected_problem_id,
              "package_sha256": expected_package_sha256, "evidence_sha256": expected_evidence_sha256}
    return FederationAssessment(accepted, tuple(sorted(accepted_reviewers)),
        tuple(sorted(accepted_orgs)), tuple(rejected), tuple(blockers), digest(report))


class RegistryBackend:
    """Storage contract. Implementations must provide atomic append and durable reads."""
    def load_snapshot(self) -> RegistrySnapshot:
        raise NotImplementedError

    def append_event(self, event: RegistryEvent, expected_head_sha256: str) -> bool:
        """Atomically compare head and append; False means conflict or unavailable."""
        raise NotImplementedError


def append_registry_event(backend: RegistryBackend, event: RegistryEvent,
                          expected_head_sha256: str) -> bool:
    event.validate()
    if not isinstance(expected_head_sha256, str) or not (expected_head_sha256 == "0" * 64 or _SHA.fullmatch(expected_head_sha256)):
        raise ValueError("expected registry head must be a SHA-256 digest or genesis")
    if event.previous_event_sha256 != expected_head_sha256:
        return False
    try:
        return bool(backend.append_event(event, expected_head_sha256))
    except Exception:
        return False


def make_milestone_207_authority_lookup(registry: RegistrySnapshot, *, now_utc: str):
    """Adapt registry records to Milestone 207's AuthorityRecord lookup contract."""
    from .external_authorization_gateway_207 import AuthorityRecord
    registry.validate()
    now = _utc(now_utc, "now_utc")
    def lookup(authority_id):
        reviewer = registry.reviewer(authority_id)
        if reviewer is None:
            return None
        org = registry.organization(reviewer.organization_id)
        active_keys = [k for k in registry.keys if k.authority_id == authority_id
                       and k.status == "ACTIVE"
                       and _utc(k.valid_from_utc, "key.valid_from") <= now < _utc(k.valid_until_utc, "key.valid_until")]
        key = active_keys[0] if len(active_keys) == 1 else None
        if org is None or key is None:
            return None
        role = next((r for r in reviewer.roles if r in _ALLOWED_ROLES), "")
        return AuthorityRecord(authority_id, org.organization_id, key.key_id, role,
            reviewer.scopes, org.active and not reviewer.suspended,
            reviewer.qualified and now >= _utc(reviewer.valid_from_utc, "reviewer.valid_from")
            and now < _utc(reviewer.valid_until_utc, "reviewer.valid_until"), False)
    return lookup
