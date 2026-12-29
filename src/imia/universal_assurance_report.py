"""Read-only synthesis of IMIA assurance, evidence, and verification records.

This report engine records supplied verification assertions and evidence
resolution outcomes. It never authenticates receipts, validates proofs,
promotes claims, or authorizes actions.
"""
from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from hashlib import sha256
from typing import Any

from imia.approval_receipt_assurance import (
    ApprovalReceiptVerification,
    is_adapter_verified_receipt,
)
from imia.assurance_contract import AssuranceEnvelope
from imia.evidence_resolver import EvidenceResolutionReport

_FORMAL_STATUSES = {"NOT_SUBMITTED", "PENDING", "VERIFIED", "FAILED", "UNKNOWN"}
_REPRODUCTION_STATUSES = {"NOT_RUN", "PENDING", "REPRODUCED", "FAILED", "UNKNOWN"}
_RECEIPT_STATUSES = {"NOT_PRESENT", "AUTHENTICATED", "UNAUTHENTICATED", "NOT_CHECKED", "INVALID", "VERIFICATION_FAILED"}
_VERIFICATION_STATUSES = {
    "NOT_RUN", "UNIT_TESTED", "INDEPENDENTLY_CROSS_CHECKED",
    "INDEPENDENTLY_REPRODUCED", "FORMALLY_VERIFIED", "FAILED", "UNKNOWN",
}


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


@dataclass(frozen=True)
class VerificationReceipt:
    """Caller-supplied verification assertion; not independently authenticated here."""

    receipt_id: str
    verification_type: str
    status: str
    evidence_ids: tuple[str, ...] = ()
    verifier_id: str | None = None
    observed_at: str | None = None


@dataclass(frozen=True)
class AssuranceIssue:
    code: str
    severity: str
    subject: str
    detail: str


@dataclass(frozen=True)
class UniversalAssuranceReport:
    schema_version: str
    envelope_id: str
    envelope_digest: str | None
    module_id: str
    contract_version: str
    contract_compatible: bool | None
    evidence_results: tuple[Mapping[str, Any], ...]
    verification_receipts: tuple[Mapping[str, Any], ...]
    formal_proof_status: str
    independent_reproduction_status: str
    approval_receipt_status: str
    approval_receipt_id: str | None
    approval_receipt_detail: str
    issues: tuple[AssuranceIssue, ...]
    evidence_integrity_complete: bool
    human_review_required: bool = True
    claims_promoted: bool = False
    authorization_granted: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible, deterministic report representation."""
        return {
            "schema_version": self.schema_version,
            "envelope_id": self.envelope_id,
            "envelope_digest": self.envelope_digest,
            "module_id": self.module_id,
            "contract_version": self.contract_version,
            "contract_compatible": self.contract_compatible,
            "evidence_results": [dict(item) for item in self.evidence_results],
            "verification_receipts": [dict(item) for item in self.verification_receipts],
            "formal_proof_status": self.formal_proof_status,
            "independent_reproduction_status": self.independent_reproduction_status,
            "approval_receipt_status": self.approval_receipt_status,
            "approval_receipt_id": self.approval_receipt_id,
            "approval_receipt_detail": self.approval_receipt_detail,
            "issues": [
                {"code": item.code, "severity": item.severity,
                 "subject": item.subject, "detail": item.detail}
                for item in self.issues
            ],
            "evidence_integrity_complete": self.evidence_integrity_complete,
            "human_review_required": self.human_review_required,
            "claims_promoted": self.claims_promoted,
            "authorization_granted": self.authorization_granted,
        }

    def digest(self) -> str:
        """Hash the report representation; this digest is not a signature."""
        return sha256(_canonical(self.to_dict())).hexdigest()


def build_assurance_report(
    envelope: AssuranceEnvelope,
    evidence_report: EvidenceResolutionReport,
    *,
    supported_versions: Mapping[str, Sequence[str]] | None = None,
    verification_receipts: Sequence[VerificationReceipt] = (),
    formal_proof_status: str = "NOT_SUBMITTED",
    independent_reproduction_status: str = "NOT_RUN",
    approval_receipt_status: str = "NOT_PRESENT",
    approval_receipt_verification: ApprovalReceiptVerification | None = None,
) -> UniversalAssuranceReport:
    """Join assurance inputs into an observational report without promotion.

    Receipt, proof, reproduction, and approval statuses are caller-supplied
    assertions. This function does not authenticate or independently verify
    those assertions.
    """
    if not isinstance(envelope, AssuranceEnvelope):
        raise TypeError("envelope must be an AssuranceEnvelope")
    if not isinstance(evidence_report, EvidenceResolutionReport):
        raise TypeError("evidence_report must be an EvidenceResolutionReport")
    if not isinstance(formal_proof_status, str) or formal_proof_status not in _FORMAL_STATUSES:
        raise ValueError("unsupported formal_proof_status")
    if (not isinstance(independent_reproduction_status, str)
            or independent_reproduction_status not in _REPRODUCTION_STATUSES):
        raise ValueError("unsupported independent_reproduction_status")
    if not isinstance(approval_receipt_status, str) or approval_receipt_status not in _RECEIPT_STATUSES:
        raise ValueError("unsupported approval_receipt_status")
    if approval_receipt_verification is not None:
        if not isinstance(approval_receipt_verification, ApprovalReceiptVerification):
            raise TypeError("approval_receipt_verification must be an ApprovalReceiptVerification")
        if not is_adapter_verified_receipt(approval_receipt_verification):
            raise ValueError("approval_receipt_verification must be produced by verify_durable_approval_receipt")
        approval_receipt_status = approval_receipt_verification.status
        if approval_receipt_status not in _RECEIPT_STATUSES:
            raise ValueError("unsupported adapter approval receipt status")

    issues: list[AssuranceIssue] = []
    envelope_errors = envelope.validate()
    for error in envelope_errors:
        issues.append(AssuranceIssue("INVALID_ENVELOPE", "ERROR", envelope.envelope_id, error))
    envelope_digest = None
    if not envelope_errors:
        envelope_digest = envelope.digest()

    compatibility: bool | None = None
    if supported_versions is not None:
        versions = supported_versions.get(envelope.module_id)
        compatibility = versions is not None and envelope.contract_version in versions
        if not compatibility:
            issues.append(AssuranceIssue(
                "CONTRACT_INCOMPATIBLE", "ERROR", envelope.module_id,
                f"contract version {envelope.contract_version!r} is not declared supported",
            ))

    by_id: dict[str, list[Any]] = {}
    for item in evidence_report.results:
        by_id.setdefault(item.evidence_id, []).append(item)

    evidence_rows: list[Mapping[str, Any]] = []
    all_linked_verified = bool(envelope.evidence_refs)
    for evidence_id in envelope.evidence_refs:
        matches = by_id.get(evidence_id, [])
        if len(matches) != 1:
            all_linked_verified = False
            code = "EVIDENCE_MISSING" if not matches else "EVIDENCE_AMBIGUOUS"
            issues.append(AssuranceIssue(
                code, "ERROR", evidence_id,
                "no resolver result exists" if not matches
                else "multiple resolver results share this evidence identifier",
            ))
            evidence_rows.append({
                "evidence_id": evidence_id, "status": "MISSING" if not matches else "AMBIGUOUS"
            })
            continue
        result = matches[0]
        evidence_rows.append({
            "evidence_id": result.evidence_id,
            "relative_path": result.relative_path,
            "status": result.status,
            "expected_sha256": result.expected_sha256,
            "actual_sha256": result.actual_sha256,
            "size_bytes": result.size_bytes,
            "detail": result.detail,
        })
        if result.status != "VERIFIED":
            all_linked_verified = False
            issues.append(AssuranceIssue(
                "EVIDENCE_NOT_VERIFIED", "ERROR", evidence_id,
                f"resolver status is {result.status}",
            ))

    for evidence_id in by_id:
        if evidence_id not in envelope.evidence_refs:
            issues.append(AssuranceIssue(
                "UNREFERENCED_RESOLVER_RESULT", "WARNING", evidence_id,
                "resolver result is not referenced by this assurance envelope",
            ))

    receipt_rows: list[Mapping[str, Any]] = []
    seen_receipts: set[str] = set()
    for receipt in verification_receipts:
        if not isinstance(receipt, VerificationReceipt):
            raise TypeError("verification_receipts must contain VerificationReceipt values")
        if not isinstance(receipt.receipt_id, str) or not receipt.receipt_id.strip():
            raise ValueError("verification receipt receipt_id must be a non-empty string")
        if receipt.receipt_id in seen_receipts:
            issues.append(AssuranceIssue(
                "DUPLICATE_RECEIPT_ID", "ERROR", receipt.receipt_id,
                "verification receipt identifiers must be unique",
            ))
        seen_receipts.add(receipt.receipt_id)
        if not isinstance(receipt.status, str) or receipt.status not in _VERIFICATION_STATUSES:
            raise ValueError(f"unsupported verification receipt status: {receipt.status}")
        if not isinstance(receipt.verification_type, str) or not receipt.verification_type.strip():
            raise ValueError("verification_type must be a non-empty string")
        if (not isinstance(receipt.evidence_ids, tuple)
                or any(not isinstance(item, str) or not item.strip() for item in receipt.evidence_ids)):
            raise ValueError("evidence_ids must be a tuple of non-empty strings")
        receipt_rows.append({
            "receipt_id": receipt.receipt_id,
            "verification_type": receipt.verification_type,
            "status": receipt.status,
            "evidence_ids": list(receipt.evidence_ids),
            "verifier_id": receipt.verifier_id,
            "observed_at": receipt.observed_at,
            "assertion_source": "caller_supplied_not_independently_authenticated",
        })
        if receipt.status in {"FAILED", "UNKNOWN", "NOT_RUN"}:
            issues.append(AssuranceIssue(
                "VERIFICATION_INCOMPLETE", "WARNING", receipt.receipt_id,
                f"verification receipt status is {receipt.status}",
            ))

    if formal_proof_status != "VERIFIED":
        issues.append(AssuranceIssue(
            "FORMAL_PROOF_NOT_VERIFIED", "WARNING", envelope.envelope_id,
            f"formal proof status is {formal_proof_status}",
        ))
    if independent_reproduction_status != "REPRODUCED":
        issues.append(AssuranceIssue(
            "INDEPENDENT_REPRODUCTION_INCOMPLETE", "WARNING", envelope.envelope_id,
            f"independent reproduction status is {independent_reproduction_status}",
        ))
    if approval_receipt_status != "AUTHENTICATED":
        severity = "ERROR" if approval_receipt_status == "VERIFICATION_FAILED" else "WARNING"
        issues.append(AssuranceIssue(
            "APPROVAL_RECEIPT_NOT_AUTHENTICATED", severity, envelope.envelope_id,
            f"approval receipt status is {approval_receipt_status}",
        ))
    elif approval_receipt_verification is not None:
        issues.append(AssuranceIssue(
            "APPROVAL_RECEIPT_AUTHENTICATED", "INFO", envelope.envelope_id,
            "the Module 14.16 adapter reports successful verified_lookup using the configured host key",
        ))
    else:
        issues.append(AssuranceIssue(
            "APPROVAL_AUTHENTICATION_ASSERTED", "INFO", envelope.envelope_id,
            "authentication status was supplied by the caller and was not checked by this report engine",
        ))

    if formal_proof_status == "VERIFIED" and envelope.validation_status == "FAILED":
        issues.append(AssuranceIssue(
            "CONTRADICTORY_VERIFICATION_STATES", "ERROR", envelope.envelope_id,
            "formal proof is reported VERIFIED while envelope validation is FAILED",
        ))
    if independent_reproduction_status == "REPRODUCED" and any(
        receipt.status == "FAILED" for receipt in verification_receipts
    ):
        issues.append(AssuranceIssue(
            "CONTRADICTORY_VERIFICATION_STATES", "ERROR", envelope.envelope_id,
            "independent reproduction is reported REPRODUCED while a verification receipt is FAILED",
        ))

    if envelope.validation_status in {"FAILED", "UNKNOWN", "NOT_RUN"}:
        issues.append(AssuranceIssue(
            "ENVELOPE_VALIDATION_INCOMPLETE", "WARNING", envelope.envelope_id,
            f"envelope validation status is {envelope.validation_status}",
        ))

    return UniversalAssuranceReport(
        schema_version="1.0",
        envelope_id=envelope.envelope_id,
        envelope_digest=envelope_digest,
        module_id=envelope.module_id,
        contract_version=envelope.contract_version,
        contract_compatible=compatibility,
        evidence_results=tuple(evidence_rows),
        verification_receipts=tuple(receipt_rows),
        formal_proof_status=formal_proof_status,
        independent_reproduction_status=independent_reproduction_status,
        approval_receipt_status=approval_receipt_status,
        approval_receipt_id=(
            approval_receipt_verification.approval_id
            if approval_receipt_verification is not None else None
        ),
        approval_receipt_detail=(
            approval_receipt_verification.detail
            if approval_receipt_verification is not None else
            "status supplied by caller; no cryptographic verification performed"
        ),
        issues=tuple(issues),
        evidence_integrity_complete=all_linked_verified,
    )
