"""Lean proof candidate execution and replay evidence.

A successful Lean invocation verifies only the encoded declaration under the
invoked Lean environment. It does not establish fidelity to a source conjecture
or acceptance of the scientific claim.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from typing import Callable

from imia.lean_runner import LeanRun, run_lean, assess_lean_result


def _digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def _json_digest(value: object) -> str:
    return _digest(json.dumps(value, sort_keys=True, separators=(",", ":"),
                              ensure_ascii=False, allow_nan=False).encode("utf-8"))


@dataclass(frozen=True)
class LeanProofExecution:
    schema: str
    artifact_id: str
    hypothesis_id: str
    theorem_name: str
    theorem_statement: str
    assumptions: tuple[str, ...]
    statement_digest: str
    assumptions_digest: str
    theorem_prefix_sha256: str
    candidate_sha256: str
    source_sha256: str
    lean_version: str
    mathlib_revision: str
    execution_id: str
    verifier_id: str
    environment_id: str
    returncode: int | None
    stdout: str
    stderr: str
    timed_out: bool
    formal_check_status: str
    theorem_verified: bool = False


@dataclass(frozen=True)
class IndependentReplay:
    schema: str
    artifact_id: str
    original_execution_id: str
    replay_execution_id: str
    original_verifier_id: str
    replay_verifier_id: str
    original_environment_id: str
    replay_environment_id: str
    source_match: bool
    candidate_match: bool
    statement_match: bool
    toolchain_match: bool
    replay_successful: bool
    replay_status: str
    theorem_verified: bool = False


class LeanProofConstructionEngine:
    """Execute proof candidates using the repository's pinned Lean runner."""

    def execute_candidate(
        self,
        *,
        artifact_id: str,
        hypothesis_id: str,
        theorem_name: str,
        theorem_statement: str,
        assumptions: tuple[str, ...],
        theorem_prefix: bytes,
        candidate: bytes,
        executable: str,
        lean_version: str,
        mathlib_revision: str,
        execution_id: str,
        verifier_id: str,
        environment_id: str,
        timeout_seconds: float = 60,
        runner: Callable = run_lean,
    ) -> LeanProofExecution:
        required = {
            "artifact_id": artifact_id, "hypothesis_id": hypothesis_id,
            "theorem_name": theorem_name, "theorem_statement": theorem_statement,
            "executable": executable, "lean_version": lean_version,
            "mathlib_revision": mathlib_revision, "execution_id": execution_id,
            "verifier_id": verifier_id, "environment_id": environment_id,
        }
        for name, value in required.items():
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a nonempty string")
        if not isinstance(theorem_prefix, bytes) or not theorem_prefix:
            raise ValueError("theorem_prefix must be nonempty bytes")
        if not isinstance(candidate, bytes) or not candidate:
            raise ValueError("candidate must be nonempty bytes")
        if not isinstance(assumptions, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in assumptions
        ):
            raise ValueError("assumptions must be a tuple of nonempty strings")
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")

        run = runner(theorem_prefix, candidate, executable=executable,
                     timeout_seconds=timeout_seconds)
        status = "FORMAL_CHECK_PASSED" if run.successful else (
            "FORMAL_CHECK_TIMED_OUT" if run.timed_out else "FORMAL_CHECK_FAILED"
        )
        statement_digest = _json_digest({
            "theorem_name": theorem_name, "theorem_statement": theorem_statement,
        })
        assumptions_digest = _json_digest(list(assumptions))
        return LeanProofExecution(
            schema="imia.lean-proof-execution.v1",
            artifact_id=artifact_id,
            hypothesis_id=hypothesis_id,
            theorem_name=theorem_name,
            theorem_statement=theorem_statement,
            assumptions=assumptions,
            statement_digest=statement_digest,
            assumptions_digest=assumptions_digest,
            theorem_prefix_sha256=run.theorem_sha256,
            candidate_sha256=run.candidate_sha256,
            source_sha256=run.source_sha256,
            lean_version=lean_version,
            mathlib_revision=mathlib_revision,
            execution_id=execution_id,
            verifier_id=verifier_id,
            environment_id=environment_id,
            returncode=run.returncode,
            stdout=run.stdout,
            stderr=run.stderr,
            timed_out=run.timed_out,
            formal_check_status=status,
            theorem_verified=False,
        )

    def verify_independent_replay(
        self,
        original: LeanProofExecution,
        replay: LeanRun,
        *,
        replay_execution_id: str,
        replay_verifier_id: str,
        replay_environment_id: str,
        theorem_prefix: bytes,
        candidate: bytes,
        statement: str,
        assumptions: tuple[str, ...],
        lean_version: str,
        mathlib_revision: str,
    ) -> IndependentReplay:
        """Compare a second actual LeanRun to the exact original proof inputs."""
        for name, value in {
            "replay_execution_id": replay_execution_id,
            "replay_verifier_id": replay_verifier_id,
            "replay_environment_id": replay_environment_id,
        }.items():
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be nonempty")
        if replay_execution_id == original.execution_id:
            raise ValueError("independent replay requires a distinct execution_id")
        if replay_verifier_id == original.verifier_id:
            raise ValueError("independent replay requires a distinct verifier_id")

        expected_statement = _json_digest({
            "theorem_name": original.theorem_name, "theorem_statement": statement,
        })
        expected_assumptions = _json_digest(list(assumptions))
        source_match = (
            replay.theorem_sha256 == _digest(theorem_prefix)
            and replay.candidate_sha256 == _digest(candidate)
            and replay.source_sha256 == _digest(theorem_prefix + candidate + b"\n")
            and replay.source_sha256 == original.source_sha256
        )
        candidate_match = replay.candidate_sha256 == original.candidate_sha256
        statement_match = (
            expected_statement == original.statement_digest
            and expected_assumptions == original.assumptions_digest
        )
        toolchain_match = (
            lean_version == original.lean_version
            and mathlib_revision == original.mathlib_revision
        )
        successful = replay.successful
        passed = all((source_match, candidate_match, statement_match,
                      toolchain_match, successful))
        return IndependentReplay(
            schema="imia.lean-independent-replay.v1",
            artifact_id=original.artifact_id,
            original_execution_id=original.execution_id,
            replay_execution_id=replay_execution_id,
            original_verifier_id=original.verifier_id,
            replay_verifier_id=replay_verifier_id,
            original_environment_id=original.environment_id,
            replay_environment_id=replay_environment_id,
            source_match=source_match,
            candidate_match=candidate_match,
            statement_match=statement_match,
            toolchain_match=toolchain_match,
            replay_successful=successful,
            replay_status=("REPLAY_MATCHED_REVIEW_REQUIRED" if passed
                           else "REPLAY_MISMATCH_OR_FAILURE"),
            theorem_verified=False,
        )
