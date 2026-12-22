"""Versioned statement registry and conservative Lean conformance assessment.

This module binds exact source text, problem scope, assumptions, Lean declaration
metadata, source bytes, and an existing prover execution record. It does not parse
Lean semantics, run Lean, authenticate a runner, or establish theorem truth.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

from imia.millennium_adapters import OPEN, SOLVED, get_problem_adapter
from imia.proof_search_execution import ProofSearchExecution


FORMALIZATION_COVERAGE = frozenset({"NOT_FORMALIZED", "PARTIAL", "COMPLETE"})
STATEMENT_STATES = frozenset({"REGISTERED", "SUPERSEDED"})
CONFORMANCE_STATES = frozenset({
    "BLOCKED", "STATEMENT_MISMATCH", "ASSUMPTION_MISMATCH",
    "DECLARATION_MISMATCH", "SOURCE_MISMATCH", "EXECUTION_MISMATCH",
    "METADATA_CONFORMANT", "KERNEL_EXECUTION_RECORDED",
})


def sha256_text(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("text value is required")
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha256_bytes(value: bytes) -> str:
    if not isinstance(value, bytes):
        raise ValueError("source must be bytes")
    return hashlib.sha256(value).hexdigest()


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")).hexdigest()


def _required(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


@dataclass(frozen=True)
class FormalStatementVersion:
    problem_id: str
    statement_id: str
    version: int
    source_reference: str
    source_sha256: str
    statement_text: str
    statement_text_sha256: str
    assumptions: tuple[str, ...]
    scope: str
    status: str = "REGISTERED"
    record_sha256: str = ""

    def payload(self) -> dict:
        return {
            "problem_id": self.problem_id, "statement_id": self.statement_id,
            "version": self.version, "source_reference": self.source_reference,
            "source_sha256": self.source_sha256,
            "statement_text": self.statement_text,
            "statement_text_sha256": self.statement_text_sha256,
            "assumptions": list(self.assumptions), "scope": self.scope,
            "status": self.status,
        }

    def validate(self) -> None:
        adapter = get_problem_adapter(self.problem_id)
        _required(self.statement_id, "statement_id")
        _required(self.source_reference, "source_reference")
        _required(self.statement_text, "statement_text")
        _required(self.scope, "scope")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
        if not re.fullmatch(r"[0-9a-f]{64}", self.source_sha256 or ""):
            raise ValueError("source_sha256 must be lowercase SHA-256")
        if self.statement_text_sha256 != sha256_text(self.statement_text):
            raise ValueError("statement text digest mismatch")
        if not isinstance(self.assumptions, tuple) or any(
            not isinstance(x, str) or not x.strip() for x in self.assumptions
        ):
            raise ValueError("assumptions must be a tuple of non-empty strings")
        if len(set(self.assumptions)) != len(self.assumptions):
            raise ValueError("assumptions must be unique")
        if self.status not in STATEMENT_STATES:
            raise ValueError("unsupported statement status")
        if self.problem_id == "poincare-conjecture" and adapter.status != SOLVED:
            raise ValueError("Poincare positive-control status mismatch")
        if not self.record_sha256 or self.record_sha256 != _digest(self.payload()):
            raise ValueError("statement record digest mismatch")


@dataclass(frozen=True)
class FormalStatementRegistry:
    versions: tuple[FormalStatementVersion, ...] = ()


def register_statement(
    registry: FormalStatementRegistry, *, problem_id: str, statement_id: str,
    source_reference: str, source_bytes: bytes, statement_text: str,
    assumptions: Iterable[str], scope: str,
) -> FormalStatementRegistry:
    validate_statement_registry(registry)
    adapter = get_problem_adapter(problem_id)
    if not isinstance(source_bytes, bytes) or not source_bytes:
        raise ValueError("non-empty source_bytes are required")
    _required(statement_id, "statement_id")
    prior = [x for x in registry.versions if x.statement_id == statement_id]
    if prior and any(x.problem_id != problem_id for x in prior):
        raise ValueError("statement_id cannot be reused across problems")
    version = max((x.version for x in prior), default=0) + 1
    updated = tuple(
        FormalStatementVersion(**{**asdict(x), "status": "SUPERSEDED",
                                  "record_sha256": ""})
        for x in registry.versions
    )
    # Recompute superseded records after changing their status.
    normalized = []
    for item in updated:
        payload = item.payload()
        normalized.append(FormalStatementVersion(**payload,
                                                  record_sha256=_digest(payload)))
    record = FormalStatementVersion(
        problem_id=adapter.problem_id, statement_id=statement_id,
        version=version, source_reference=source_reference,
        source_sha256=sha256_bytes(source_bytes), statement_text=statement_text,
        statement_text_sha256=sha256_text(statement_text),
        assumptions=tuple(assumptions), scope=scope,
    )
    record.validate()
    payload = record.payload()
    record = FormalStatementVersion(**payload, record_sha256=_digest(payload))
    result = FormalStatementRegistry(tuple(normalized) + (record,))
    validate_statement_registry(result)
    return result


def validate_statement_registry(registry: FormalStatementRegistry) -> None:
    if not isinstance(registry, FormalStatementRegistry):
        raise ValueError("FormalStatementRegistry required")
    identities = set()
    latest = {}
    for item in registry.versions:
        item.validate()
        key = (item.problem_id, item.statement_id, item.version)
        if key in identities:
            raise ValueError("duplicate statement version")
        identities.add(key)
        latest.setdefault((item.problem_id, item.statement_id), []).append(item.version)
    for versions in latest.values():
        if sorted(versions) != list(range(1, max(versions) + 1)):
            raise ValueError("statement versions must be contiguous")


def get_statement(registry: FormalStatementRegistry, problem_id: str,
                  statement_id: str, version: int | None = None) -> FormalStatementVersion:
    validate_statement_registry(registry)
    matches = [x for x in registry.versions
               if x.problem_id == problem_id and x.statement_id == statement_id
               and (version is None or x.version == version)]
    if not matches:
        raise ValueError("registered statement version not found")
    return max(matches, key=lambda x: x.version) if version is None else matches[0]


@dataclass(frozen=True)
class LeanDeclarationBinding:
    problem_id: str
    statement_id: str
    statement_version: int
    declaration_name: str
    formal_statement_sha256: str
    formal_source_sha256: str
    declared_assumptions: tuple[str, ...]
    coverage: str
    source_bytes: bytes


@dataclass(frozen=True)
class LeanConformanceAssessment:
    problem_id: str
    statement_id: str
    statement_version: int
    declaration_name: str
    status: str
    reasons: tuple[str, ...]
    statement_sha256: str
    formal_source_sha256: str
    execution_result_sha256: str
    coverage: str
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


def assess_lean_conformance(
    statement: FormalStatementVersion, binding: LeanDeclarationBinding,
    execution: ProofSearchExecution | None = None,
) -> LeanConformanceAssessment:
    statement.validate()
    if not isinstance(binding, LeanDeclarationBinding):
        raise ValueError("LeanDeclarationBinding required")
    reasons = []
    status = "METADATA_CONFORMANT"
    if (binding.problem_id, binding.statement_id, binding.statement_version) != (
        statement.problem_id, statement.statement_id, statement.version
    ):
        status = "STATEMENT_MISMATCH"
        reasons.append("Lean binding does not identify the exact registered statement version.")
    if binding.formal_statement_sha256 != statement.statement_text_sha256:
        status = "STATEMENT_MISMATCH"
        reasons.append("Formal statement digest differs from registered statement text digest.")
    if tuple(binding.declared_assumptions) != tuple(statement.assumptions):
        status = "ASSUMPTION_MISMATCH"
        reasons.append("Declared assumptions do not exactly match registered assumptions.")
    if not isinstance(binding.declaration_name, str) or not re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_'.]*", binding.declaration_name
    ):
        status = "DECLARATION_MISMATCH"
        reasons.append("Lean declaration name is missing or malformed.")
    if binding.coverage not in FORMALIZATION_COVERAGE:
        raise ValueError("unsupported formalization coverage")
    if not isinstance(binding.source_bytes, bytes) or not binding.source_bytes:
        status = "SOURCE_MISMATCH"
        reasons.append("Lean source bytes are missing.")
        actual_source_digest = ""
    else:
        actual_source_digest = sha256_bytes(binding.source_bytes)
        if binding.formal_source_sha256 != actual_source_digest:
            status = "SOURCE_MISMATCH"
            reasons.append("Lean source digest does not match supplied source bytes.")
        # This is a conservative presence check, not a Lean parser or elaborator.
        declaration_pattern = re.compile(
            r"(?m)^\\s*(?:theorem|lemma|def)\\s+"
            + re.escape(binding.declaration_name) + r"\\b"
        )
        if not declaration_pattern.search(binding.source_bytes.decode("utf-8", errors="replace")):
            status = "DECLARATION_MISMATCH"
            reasons.append("Named declaration was not found by the conservative source-text check.")
    if binding.coverage != "COMPLETE" and status == "METADATA_CONFORMANT":
        status = "BLOCKED"
        reasons.append("Formalization coverage is not COMPLETE; partial research remains explicitly incomplete.")
    execution_digest = ""
    if execution is not None:
        execution_digest = execution.result_sha256
        if (execution.problem_id != statement.problem_id
            or execution.statement_sha256 != statement.statement_text_sha256
            or execution.source_sha256 != actual_source_digest
            or execution.status != "EXECUTED"
            or execution.proof_validity != "NOT_VERIFIED"):
            status = "EXECUTION_MISMATCH"
            reasons.append("Execution record does not match statement, source, successful runner status, or safety invariant.")
        elif status == "METADATA_CONFORMANT":
            status = "KERNEL_EXECUTION_RECORDED"
            reasons.append("Caller-supplied runner reports success; runner identity and kernel execution are not authenticated here.")
    return LeanConformanceAssessment(
        statement.problem_id, statement.statement_id, statement.version,
        binding.declaration_name, status, tuple(reasons),
        statement.statement_text_sha256, actual_source_digest, execution_digest,
        binding.coverage,
    )
