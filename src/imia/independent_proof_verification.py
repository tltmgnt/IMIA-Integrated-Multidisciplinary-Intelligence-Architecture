"""Independent proof verification assessment over candidate-bound execution evidence.

This module validates checker attestations; it does not execute Lean or
cryptographically authenticate verifier identities. A VERIFIED assessment means
the configured evidence policy was satisfied, not that this module proved a
theorem independently by itself.
"""
from dataclasses import dataclass
import hashlib
import json
from typing import Iterable

from .execution_evidence_registry import (
    ExecutionEvidenceRegistry,
    validate_execution_registry,
)


CHECK_STATUSES = frozenset({"PASS", "FAIL", "INCONCLUSIVE"})


@dataclass(frozen=True)
class VerificationAttestation:
    attestation_id: str
    candidate_id: str
    execution_result_sha256: str
    statement_sha256: str
    source_sha256: str
    theorem_name: str
    verifier_id: str
    checker_profile: str
    check_status: str
    imported_axioms: tuple[str, ...]
    result_sha256: str


@dataclass(frozen=True)
class IndependentVerificationAssessment:
    candidate_id: str
    execution_result_sha256: str
    status: str
    accepted_attestation_ids: tuple[str, ...]
    rejected_attestation_ids: tuple[str, ...]
    reasons: tuple[str, ...]
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _attestation_payload(item: VerificationAttestation) -> dict[str, object]:
    return {
        "attestation_id": item.attestation_id,
        "candidate_id": item.candidate_id,
        "execution_result_sha256": item.execution_result_sha256,
        "statement_sha256": item.statement_sha256,
        "source_sha256": item.source_sha256,
        "theorem_name": item.theorem_name,
        "verifier_id": item.verifier_id,
        "checker_profile": item.checker_profile,
        "check_status": item.check_status,
        "imported_axioms": list(item.imported_axioms),
    }


def create_verification_attestation(
    *,
    attestation_id: str,
    candidate_id: str,
    execution_result_sha256: str,
    statement_sha256: str,
    source_sha256: str,
    theorem_name: str,
    verifier_id: str,
    checker_profile: str,
    check_status: str,
    imported_axioms: Iterable[str] = (),
) -> VerificationAttestation:
    """Create a deterministic, self-consistent attestation record.

    The digest detects accidental or subsequent mutation; it is not a digital
    signature and does not authenticate the claimed verifier identity.
    """
    item = VerificationAttestation(
        attestation_id=attestation_id,
        candidate_id=candidate_id,
        execution_result_sha256=execution_result_sha256,
        statement_sha256=statement_sha256,
        source_sha256=source_sha256,
        theorem_name=theorem_name,
        verifier_id=verifier_id,
        checker_profile=checker_profile,
        check_status=check_status,
        imported_axioms=tuple(imported_axioms),
        result_sha256="",
    )
    digest = _sha256(json.dumps(
        _attestation_payload(item), sort_keys=True, separators=(",", ":")
    ).encode())
    return VerificationAttestation(**{
        **item.__dict__, "result_sha256": digest
    })


def _validate_attestation(item: VerificationAttestation) -> None:
    if not isinstance(item, VerificationAttestation):
        raise ValueError("attestation must be VerificationAttestation")
    for field_name in (
        "attestation_id", "candidate_id", "execution_result_sha256",
        "statement_sha256", "source_sha256", "theorem_name",
        "verifier_id", "checker_profile",
    ):
        value = getattr(item, field_name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(field_name + " is required")
    for field_name in ("execution_result_sha256", "statement_sha256", "source_sha256", "result_sha256"):
        value = getattr(item, field_name)
        if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise ValueError("invalid " + field_name)
    if item.check_status not in CHECK_STATUSES:
        raise ValueError("unsupported checker status")
    if not isinstance(item.imported_axioms, tuple) or any(
        not isinstance(name, str) or not name.strip()
        for name in item.imported_axioms
    ):
        raise ValueError("imported_axioms must be non-empty strings")
    if len(set(item.imported_axioms)) != len(item.imported_axioms):
        raise ValueError("duplicate imported axiom")
    expected = _sha256(json.dumps(
        _attestation_payload(item), sort_keys=True, separators=(",", ":")
    ).encode())
    if item.result_sha256 != expected:
        raise ValueError("attestation digest mismatch")


def assess_independent_verification(
    registry: ExecutionEvidenceRegistry,
    candidate_id: str,
    theorem_name: str,
    attestations: Iterable[VerificationAttestation],
    allowed_axioms: Iterable[str] = (),
    minimum_independent_verifiers: int = 2,
) -> IndependentVerificationAssessment:
    """Assess checker evidence without mutating the execution or proof registries.

    VERIFIED requires a matching successful execution plus the configured
    minimum number of PASS attestations from distinct verifier IDs AND distinct
    checker profiles, with identical theorem/source/statement bindings and
    imported axioms contained in the explicit allowlist.
    """
    validate_execution_registry(registry)
    if not isinstance(candidate_id, str) or not candidate_id.strip():
        raise ValueError("candidate_id is required")
    if not isinstance(theorem_name, str) or not theorem_name.strip():
        raise ValueError("theorem_name is required")
    if isinstance(minimum_independent_verifiers, bool) or not isinstance(
        minimum_independent_verifiers, int
    ) or minimum_independent_verifiers < 2:
        raise ValueError("minimum_independent_verifiers must be at least 2")
    allowed = tuple(allowed_axioms)
    if any(not isinstance(name, str) or not name.strip() for name in allowed):
        raise ValueError("allowed_axioms must contain non-empty strings")
    if len(set(allowed)) != len(allowed):
        raise ValueError("allowed_axioms must be unique")

    entries = [
        entry for entry in registry.entries
        if entry.binding.candidate_id == candidate_id
    ]
    if not entries:
        raise ValueError("candidate has no registered execution evidence")
    successful = [e for e in entries if e.execution.status == "EXECUTED"]
    if not successful:
        return IndependentVerificationAssessment(
            candidate_id, "", "BLOCKED_NO_SUCCESSFUL_EXECUTION", (), (),
            ("No successful candidate execution is registered.",),
        )
    # Assess the most recent successful execution; earlier attempts remain intact.
    entry = successful[-1]
    execution = entry.execution
    items = tuple(attestations)
    ids = set()
    for item in items:
        _validate_attestation(item)
        if item.attestation_id in ids:
            raise ValueError("duplicate attestation_id")
        ids.add(item.attestation_id)

    matching = []
    rejected = []
    reasons = []
    allowed_set = set(allowed)
    for item in items:
        if item.candidate_id != candidate_id or item.execution_result_sha256 != execution.result_sha256:
            continue
        if (
            item.statement_sha256 != execution.statement_sha256
            or item.source_sha256 != execution.source_sha256
            or item.theorem_name != theorem_name
        ):
            rejected.append(item.attestation_id)
            reasons.append("Attestation identity, theorem, or digest binding mismatch.")
            continue
        unexpected = sorted(set(item.imported_axioms) - allowed_set)
        if unexpected:
            rejected.append(item.attestation_id)
            reasons.append("Unapproved imported axioms: " + ", ".join(unexpected))
            continue
        matching.append(item)

    if any(item.check_status == "FAIL" for item in matching):
        status = "REJECTED"
        reasons.append("At least one matching independent checker reported FAIL.")
    elif any(item.check_status == "INCONCLUSIVE" for item in matching):
        status = "INCONCLUSIVE"
        reasons.append("At least one matching independent checker was inconclusive.")
    else:
        passing = [item for item in matching if item.check_status == "PASS"]
        verifier_ids = {item.verifier_id for item in passing}
        profiles = {item.checker_profile for item in passing}
        if len(verifier_ids) >= minimum_independent_verifiers and len(profiles) >= minimum_independent_verifiers:
            status = "VERIFIED"
            reasons.append("Configured independent-checker evidence threshold satisfied.")
        else:
            status = "INSUFFICIENT_INDEPENDENT_EVIDENCE"
            reasons.append(
                "Insufficient distinct passing verifier identities and checker profiles."
            )

    return IndependentVerificationAssessment(
        candidate_id=candidate_id,
        execution_result_sha256=execution.result_sha256,
        status=status,
        accepted_attestation_ids=tuple(
            item.attestation_id for item in matching if item.check_status == "PASS"
        ),
        rejected_attestation_ids=tuple(rejected),
        reasons=tuple(reasons),
    )
