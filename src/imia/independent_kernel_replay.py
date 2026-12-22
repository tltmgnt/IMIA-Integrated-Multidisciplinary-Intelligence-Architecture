"""Independent replay of authenticated Lean kernel-result attestations.

The replay runner is injected by the caller; this module never launches a
process. A replay is evidence only and never mutates proof or claim state.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Callable

from .formal_statement_registry import FormalStatementVersion
from .execution_evidence_registry import ExecutionEvidenceEntry
from .lean_kernel_attestation import (
    SignedKernelAttestation, assess_kernel_attestation,
)


REPLAY_STATUSES = frozenset({
    "INDEPENDENT_REPLAY_CONFIRMED", "REPLAY_REJECTED",
    "REPLAY_MISMATCH", "REPLAY_INCONCLUSIVE",
})


@dataclass(frozen=True)
class LeanReplayResult:
    replay_runner_id: str
    environment_id: str
    lean_version: str
    kernel_version: str
    kernel_binary_sha256: str
    project_manifest_sha256: str
    theorem_name: str
    statement_sha256: str
    source_sha256: str
    kernel_outcome: str
    returncode: int | None
    timed_out: bool = False


@dataclass(frozen=True)
class IndependentReplayRecord:
    replay_id: str
    original_attestation_id: str
    candidate_id: str
    statement_id: str
    statement_version: int
    source_sha256: str
    original_execution_sha256: str
    replay_runner_id: str
    environment_id: str
    status: str
    reasons: tuple[str, ...]
    result_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class IndependentReplayRegistry:
    records: tuple[IndependentReplayRecord, ...] = ()


ReplayRunner = Callable[[bytes, FormalStatementVersion], LeanReplayResult]


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _digest(value: object) -> str:
    return _sha(json.dumps(value, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False).encode("utf-8"))


def _valid_digest(value: str) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def replay_kernel_attestation(
    *,
    replay_id: str,
    artifact: bytes,
    statement: FormalStatementVersion,
    execution_entry: ExecutionEvidenceEntry,
    original_attestation: SignedKernelAttestation,
    trusted_keys: dict[str, bytes],
    runner: ReplayRunner,
) -> IndependentReplayRecord:
    """Replay exact source in an injected second runner and compare evidence."""
    if not isinstance(replay_id, str) or not replay_id.strip():
        raise ValueError("replay_id is required")
    if not isinstance(artifact, bytes) or not artifact:
        raise ValueError("artifact must be non-empty bytes")
    if not isinstance(statement, FormalStatementVersion):
        raise ValueError("FormalStatementVersion required")
    statement.validate()
    if not callable(runner):
        raise ValueError("an explicit replay runner is required")

    source_digest = _sha(artifact)
    if source_digest != statement.source_sha256:
        raise ValueError("artifact bytes do not match registered statement source digest")

    original = assess_kernel_attestation(
        original_attestation, statement=statement,
        execution_entry=execution_entry, trusted_keys=trusted_keys,
    )
    if original.status != "AUTHENTICATED_KERNEL_ACCEPTED":
        raise ValueError("original attestation must be authenticated and kernel-accepted")

    payload = original_attestation.payload
    try:
        result = runner(artifact, statement)
    except Exception as exc:
        result = None
        runner_error = type(exc).__name__
    else:
        runner_error = ""

    reasons = []
    if not isinstance(result, LeanReplayResult):
        status = "REPLAY_INCONCLUSIVE"
        reasons.append("Replay runner did not return a LeanReplayResult.")
        replay_runner_id = ""
        environment_id = ""
    else:
        replay_runner_id = result.replay_runner_id
        environment_id = result.environment_id
        required_text = (
            result.replay_runner_id, result.environment_id, result.lean_version,
            result.kernel_version, result.theorem_name,
        )
        if any(not isinstance(value, str) or not value.strip() for value in required_text):
            raise ValueError("replay runner identity, environment, toolchain and theorem are required")
        for field in ("kernel_binary_sha256", "project_manifest_sha256",
                      "statement_sha256", "source_sha256"):
            if not _valid_digest(getattr(result, field)):
                raise ValueError(field + " must be lowercase SHA-256")
        if result.timed_out or result.returncode is None:
            status = "REPLAY_INCONCLUSIVE"
            reasons.append("Independent replay timed out or returned no exit code.")
        else:
            mismatches = []
            if result.replay_runner_id == payload.runner_id:
                mismatches.append("replay runner is not distinct from original runner")
            if result.statement_sha256 != statement.statement_text_sha256:
                mismatches.append("statement digest mismatch")
            if result.source_sha256 != source_digest:
                mismatches.append("source digest mismatch")
            if result.lean_version != payload.lean_version:
                mismatches.append("Lean version mismatch")
            if result.kernel_version != payload.kernel_version:
                mismatches.append("kernel version mismatch")
            if result.kernel_binary_sha256 != payload.kernel_binary_sha256:
                mismatches.append("kernel binary digest mismatch")
            if result.project_manifest_sha256 != payload.project_manifest_sha256:
                mismatches.append("project manifest digest mismatch")
            if result.theorem_name.strip() == "":
                mismatches.append("theorem name missing")
            if mismatches:
                status = "REPLAY_MISMATCH"
                reasons.extend(mismatches)
            elif result.kernel_outcome == "KERNEL_REJECTED" or result.returncode != 0:
                status = "REPLAY_REJECTED"
                reasons.append("Independent kernel replay did not accept the theorem.")
            elif result.kernel_outcome != payload.kernel_outcome:
                status = "REPLAY_MISMATCH"
                reasons.append("kernel outcome mismatch")
            else:
                status = "INDEPENDENT_REPLAY_CONFIRMED"
                reasons.append("Independent runner reproduced the authenticated kernel-accepted outcome.")

    if runner_error:
        reasons.append("Replay runner raised " + runner_error + ".")
    fields = {
        "replay_id": replay_id,
        "original_attestation_id": payload.attestation_id,
        "candidate_id": execution_entry.binding.candidate_id,
        "statement_id": statement.statement_id,
        "statement_version": statement.version,
        "source_sha256": source_digest,
        "original_execution_sha256": execution_entry.execution.result_sha256,
        "replay_runner_id": replay_runner_id,
        "environment_id": environment_id,
        "status": status,
        "reasons": reasons,
        "proof_validity": "NOT_VERIFIED",
        "claim_state_mutated": False,
    }
    return IndependentReplayRecord(
        **{**fields, "reasons": tuple(reasons), "result_sha256": _digest(fields)}
    )


def append_independent_replay(
    registry: IndependentReplayRegistry, record: IndependentReplayRecord,
) -> IndependentReplayRegistry:
    """Append a validated immutable replay record; replay IDs are single-use."""
    validate_independent_replay_registry(registry)
    if not isinstance(record, IndependentReplayRecord):
        raise ValueError("IndependentReplayRecord required")
    if record.replay_id in {item.replay_id for item in registry.records}:
        raise ValueError("duplicate replay_id")
    if record.proof_validity != "NOT_VERIFIED" or record.claim_state_mutated:
        raise ValueError("replay record cannot assert proof validity or mutate claims")
    fields = asdict(record)
    observed = fields.pop("result_sha256")
    fields["reasons"] = list(record.reasons)
    if _digest(fields) != observed:
        raise ValueError("replay record digest mismatch")
    updated = IndependentReplayRegistry(registry.records + (record,))
    validate_independent_replay_registry(updated)
    return updated


def validate_independent_replay_registry(registry: IndependentReplayRegistry) -> None:
    if not isinstance(registry, IndependentReplayRegistry):
        raise ValueError("IndependentReplayRegistry required")
    ids = set()
    for record in registry.records:
        if record.replay_id in ids:
            raise ValueError("duplicate replay_id")
        ids.add(record.replay_id)
        fields = asdict(record)
        observed = fields.pop("result_sha256")
        fields["reasons"] = list(record.reasons)
        if _digest(fields) != observed:
            raise ValueError("replay record digest mismatch")
        if record.status not in REPLAY_STATUSES:
            raise ValueError("unsupported replay status")
        if record.proof_validity != "NOT_VERIFIED" or record.claim_state_mutated:
            raise ValueError("invalid proof-state semantics")
