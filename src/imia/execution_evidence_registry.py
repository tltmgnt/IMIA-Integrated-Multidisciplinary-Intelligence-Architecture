"""Append-only, candidate-bound registry for prover execution records.

Execution evidence is retained and validated against an explicit candidate-to-
claim binding. It is not a proof certificate and never changes claim status.
"""
from dataclasses import dataclass
import hashlib
import json
import re

from .proof_registry import ProofRegistry
from .proof_search_execution import ProofSearchExecution


EXECUTION_STATUSES = frozenset({"NOT_RUN", "EXECUTED", "TIMED_OUT", "FAILED"})


@dataclass(frozen=True)
class CandidateExecutionBinding:
    candidate_id: str
    claim_id: str
    problem_id: str
    statement: str
    source_sha256: str


@dataclass(frozen=True)
class ExecutionEvidenceEntry:
    evidence_id: str
    binding: CandidateExecutionBinding
    execution: ProofSearchExecution


@dataclass(frozen=True)
class ExecutionEvidenceRegistry:
    entries: tuple[ExecutionEvidenceEntry, ...] = ()


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _execution_payload(record: ProofSearchExecution) -> dict[str, object]:
    return {
        "candidate_id": record.candidate_id,
        "problem_id": record.problem_id,
        "statement_sha256": record.statement_sha256,
        "source_sha256": record.source_sha256,
        "runner_profile": record.runner_profile,
        "runner_id": record.runner_id,
        "arguments": list(record.arguments),
        "lean_version": record.lean_version,
        "timeout_seconds": record.timeout_seconds,
        "status": record.status,
        "returncode": record.returncode,
        "stdout": record.stdout,
        "stderr": record.stderr,
        "proof_validity": record.proof_validity,
    }


def _validate_binding(binding: CandidateExecutionBinding) -> None:
    if not isinstance(binding, CandidateExecutionBinding):
        raise ValueError("binding must be CandidateExecutionBinding")
    for field_name in ("candidate_id", "claim_id", "problem_id", "statement"):
        value = getattr(binding, field_name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(field_name + " is required")
    if not isinstance(binding.source_sha256, str) or not re.fullmatch(
        r"[0-9a-f]{64}", binding.source_sha256
    ):
        raise ValueError("invalid binding source digest")


def validate_execution_registry(registry: ExecutionEvidenceRegistry) -> None:
    """Validate uniqueness, immutable identity bindings, and execution digests."""
    if not isinstance(registry, ExecutionEvidenceRegistry):
        raise ValueError("registry must be ExecutionEvidenceRegistry")
    seen_ids = set()
    seen_pairs = set()
    for entry in registry.entries:
        _validate_binding(entry.binding)
        record = entry.execution
        if not isinstance(record, ProofSearchExecution):
            raise ValueError("entry must contain ProofSearchExecution")
        if entry.evidence_id != "execution-" + record.result_sha256:
            raise ValueError("evidence ID does not match execution digest")
        if entry.evidence_id in seen_ids:
            raise ValueError("duplicate execution evidence")
        seen_ids.add(entry.evidence_id)
        pair = (entry.binding.candidate_id, record.result_sha256)
        if pair in seen_pairs:
            raise ValueError("duplicate execution for candidate")
        seen_pairs.add(pair)
        if record.candidate_id != entry.binding.candidate_id:
            raise ValueError("candidate identity mismatch")
        if record.problem_id != entry.binding.problem_id:
            raise ValueError("problem identity mismatch")
        if record.statement_sha256 != _sha256(entry.binding.statement.encode("utf-8")):
            raise ValueError("statement digest mismatch")
        if record.source_sha256 != entry.binding.source_sha256:
            raise ValueError("source digest mismatch")
        if record.status not in EXECUTION_STATUSES:
            raise ValueError("unsupported execution status")
        if record.proof_validity != "NOT_VERIFIED":
            raise ValueError("execution evidence cannot certify proof validity")
        expected = _sha256(json.dumps(
            _execution_payload(record), sort_keys=True, separators=(",", ":")
        ).encode())
        if record.result_sha256 != expected:
            raise ValueError("execution result digest mismatch")


def append_execution(
    registry: ExecutionEvidenceRegistry,
    proof_registry: ProofRegistry,
    binding: CandidateExecutionBinding,
    execution: ProofSearchExecution,
) -> ExecutionEvidenceRegistry:
    """Return a new registry with one validated execution record appended.

    Candidate binding must match an existing claim's exact statement and
    problem identifier. Source digest is supplied by the binding because the
    general proof claim schema does not own a source-digest field. Existing
    entries are never overwritten; separate attempts remain separately visible.
    """
    validate_execution_registry(registry)
    _validate_binding(binding)
    errors = proof_registry.validate()
    if errors:
        raise ValueError("invalid proof registry: " + "; ".join(errors))
    claims = {claim.id: claim for claim in proof_registry.claims}
    claim = claims.get(binding.claim_id)
    if claim is None:
        raise ValueError("binding references unknown proof claim")
    if claim.statement != binding.statement:
        raise ValueError("candidate statement does not match registered claim")
    if claim.id.split(":", 1)[0] != binding.problem_id and not any(
        item == binding.problem_id for item in claim.provenance
    ):
        raise ValueError("problem identity is not established by claim provenance")
    if execution.candidate_id != binding.candidate_id:
        raise ValueError("execution candidate does not match binding")
    candidate_entry = ExecutionEvidenceEntry(
        evidence_id="execution-" + execution.result_sha256,
        binding=binding,
        execution=execution,
    )
    updated = ExecutionEvidenceRegistry(registry.entries + (candidate_entry,))
    validate_execution_registry(updated)
    return updated


def executions_for_candidate(
    registry: ExecutionEvidenceRegistry, candidate_id: str
) -> tuple[ExecutionEvidenceEntry, ...]:
    """Return a candidate's full execution history in append order."""
    validate_execution_registry(registry)
    if not isinstance(candidate_id, str) or not candidate_id.strip():
        raise ValueError("candidate_id is required")
    return tuple(
        entry for entry in registry.entries
        if entry.binding.candidate_id == candidate_id
    )


def to_dict(registry: ExecutionEvidenceRegistry) -> dict[str, object]:
    """Serialize the registry to deterministic JSON-compatible data."""
    validate_execution_registry(registry)
    return {
        "schema_version": "1.0",
        "entries": [
            {
                "evidence_id": entry.evidence_id,
                "binding": {
                    "candidate_id": entry.binding.candidate_id,
                    "claim_id": entry.binding.claim_id,
                    "problem_id": entry.binding.problem_id,
                    "statement": entry.binding.statement,
                    "source_sha256": entry.binding.source_sha256,
                },
                "execution": _execution_payload(entry.execution)
                | {"result_sha256": entry.execution.result_sha256},
            }
            for entry in registry.entries
        ],
    }
