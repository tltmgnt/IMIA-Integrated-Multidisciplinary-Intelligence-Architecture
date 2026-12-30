"""Host-governed PR repair lifecycle primitives.

This module validates authorization, patch scope, execution receipts, exact-head
test evidence, and independent review. It deliberately does not launch a model,
sandbox, GitHub write, or merge operation; callers must supply trusted host
adapters and attestations.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Any


_SHA = re.compile(r"^[0-9a-f]{40}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_FORBIDDEN_PARTS = {".git", ".github", "secrets", "credentials", ".env", "vendor"}
_FORBIDDEN_SUFFIXES = {".pem", ".key", ".p12", ".pfx"}


class RepairPolicyError(ValueError):
    """Raised when a repair operation violates host policy."""


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def _utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise RepairPolicyError("timestamps must include a timezone")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class PatchFile:
    path: str
    before_sha256: str
    after_sha256: str
    additions: int
    deletions: int


@dataclass(frozen=True)
class PatchProposal:
    repository: str
    pr_number: int
    base_sha: str
    worker_id: str
    files: tuple[PatchFile, ...]
    proposal_id: str


@dataclass(frozen=True)
class HostAuthorization:
    actor: str
    repository: str
    pr_number: int
    base_sha: str
    allowed_paths: tuple[str, ...]
    max_files: int
    max_additions: int
    max_deletions: int
    issued_at: str
    expires_at: str
    approval_id: str


@dataclass(frozen=True)
class ExecutionReceipt:
    execution_id: str
    proposal_id: str
    base_sha: str
    resulting_sha: str
    worker_id: str
    sandbox_profile: str
    network_disabled: bool
    secrets_mounted: bool
    completed_at: str


@dataclass(frozen=True)
class CheckEvidence:
    name: str
    conclusion: str
    head_sha: str
    run_id: str


@dataclass(frozen=True)
class IndependentReview:
    reviewer_id: str
    reviewed_head_sha: str
    reviewed_patch_id: str
    decision: str
    findings: tuple[str, ...]
    reviewed_at: str


def validate_proposal(proposal: PatchProposal, authorization: HostAuthorization,
                      *, now: str) -> None:
    """Fail closed unless proposal is within a current, exact-scope approval."""
    if not _SHA.fullmatch(proposal.base_sha) or proposal.base_sha != authorization.base_sha:
        raise RepairPolicyError("proposal base SHA does not match authorized exact head")
    if proposal.repository != authorization.repository or proposal.pr_number != authorization.pr_number:
        raise RepairPolicyError("proposal target differs from host authorization")
    if not proposal.worker_id or not proposal.proposal_id or not authorization.actor:
        raise RepairPolicyError("worker, proposal, and authorizing actor identities are required")
    instant, issued, expires = _utc(now), _utc(authorization.issued_at), _utc(authorization.expires_at)
    if not issued <= instant < expires:
        raise RepairPolicyError("authorization is not currently valid")
    if len(proposal.files) == 0 or len(proposal.files) > authorization.max_files:
        raise RepairPolicyError("patch file count exceeds authorization")
    if len({f.path for f in proposal.files}) != len(proposal.files):
        raise RepairPolicyError("duplicate patch paths are forbidden")
    additions = deletions = 0
    for item in proposal.files:
        path = item.path
        parts = path.replace("\\", "/").split("/")
        if not path or path.startswith("/") or any(part in {"", ".", ".."} for part in parts):
            raise RepairPolicyError(f"unsafe patch path: {path!r}")
        if any(part.lower() in _FORBIDDEN_PARTS for part in parts):
            raise RepairPolicyError(f"protected path cannot be modified: {path}")
        if path.lower().endswith(tuple(_FORBIDDEN_SUFFIXES)):
            raise RepairPolicyError(f"credential or private-key file cannot be modified: {path}")
        if path not in authorization.allowed_paths:
            raise RepairPolicyError(f"path is outside authorized scope: {path}")
        if not _HEX64.fullmatch(item.before_sha256) or not _HEX64.fullmatch(item.after_sha256):
            raise RepairPolicyError(f"invalid content digest for {path}")
        if item.additions < 0 or item.deletions < 0:
            raise RepairPolicyError("negative patch statistics are invalid")
        additions += item.additions
        deletions += item.deletions
    if additions > authorization.max_additions or deletions > authorization.max_deletions:
        raise RepairPolicyError("patch size exceeds host authorization")


def validate_execution(proposal: PatchProposal, receipt: ExecutionReceipt) -> None:
    if receipt.proposal_id != proposal.proposal_id or receipt.base_sha != proposal.base_sha:
        raise RepairPolicyError("execution receipt is not bound to the authorized proposal and base")
    if receipt.worker_id != proposal.worker_id:
        raise RepairPolicyError("execution worker identity mismatch")
    if not _SHA.fullmatch(receipt.resulting_sha):
        raise RepairPolicyError("execution receipt has invalid resulting commit SHA")
    if not receipt.execution_id or not receipt.sandbox_profile:
        raise RepairPolicyError("execution identity and sandbox profile are required")
    if receipt.network_disabled is not True or receipt.secrets_mounted is not False:
        raise RepairPolicyError("sandbox must attest network disabled and no secrets mounted")
    _utc(receipt.completed_at)


def assess_acceptance(*, expected_head_sha: str, checks: Iterable[CheckEvidence],
                      required_checks: Iterable[str], review: IndependentReview,
                      implementation_worker_id: str) -> str:
    """Return a TECT-X disposition; software acceptance is not merge approval."""
    if not _SHA.fullmatch(expected_head_sha):
        return "BLOCK"
    check_list = list(checks)
    by_name = {item.name: item for item in check_list}
    required = tuple(required_checks)
    if not required or len(by_name) != len(check_list):
        return "BLOCK"
    if any(name not in by_name for name in required):
        return "REVALIDATE"
    if any(by_name[name].head_sha != expected_head_sha for name in required):
        return "REVALIDATE"
    if any(by_name[name].conclusion != "success" for name in required):
        return "REJECT"
    if review.reviewer_id == implementation_worker_id:
        return "BLOCK"
    if review.reviewed_head_sha != expected_head_sha or not review.reviewed_patch_id:
        return "REVALIDATE"
    if review.decision != "APPROVE" or review.findings:
        return "REJECT"
    _utc(review.reviewed_at)
    return "ACCEPT_SOFTWARE_REPAIR_ONLY"


class HashChain:
    """Append-only, tamper-evident event chain suitable for durable persistence."""

    def __init__(self, events: list[dict[str, Any]] | None = None):
        self.events = list(events or [])
        self.verify()

    def append(self, event_type: str, payload: dict[str, Any], *, occurred_at: str) -> dict[str, Any]:
        if not event_type:
            raise RepairPolicyError("event type is required")
        _utc(occurred_at)
        previous = self.events[-1]["event_hash"] if self.events else "0" * 64
        body = {"sequence": len(self.events), "previous_hash": previous,
                "event_type": event_type, "occurred_at": occurred_at, "payload": payload}
        record = {**body, "event_hash": hashlib.sha256(_canonical(body)).hexdigest()}
        self.events.append(record)
        return dict(record)

    def verify(self) -> bool:
        previous = "0" * 64
        for index, record in enumerate(self.events):
            body = {key: record[key] for key in
                    ("sequence", "previous_hash", "event_type", "occurred_at", "payload")}
            expected = hashlib.sha256(_canonical(body)).hexdigest()
            if body["sequence"] != index or body["previous_hash"] != previous:
                raise RepairPolicyError("repair event chain sequence or predecessor mismatch")
            if record.get("event_hash") != expected:
                raise RepairPolicyError("repair event chain integrity failure")
            _utc(body["occurred_at"])
            previous = expected
        return True
