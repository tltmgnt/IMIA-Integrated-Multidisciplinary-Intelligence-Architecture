"""Milestone 213: deterministic comparison of proof and reproduction artifacts.

Digest equality establishes byte identity only. Digest disagreement identifies a
difference but does not establish mathematical inequivalence. This module never
promotes proof validity or theorem resolution.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Mapping

_SHA = re.compile(r"^[0-9a-f]{64}$")
_REQUIRED_FIELDS = (
    "statement", "formal_statement", "source", "project_manifest",
    "toolchain_manifest", "environment_manifest", "kernel_result",
    "proof_trace", "dependency_manifest",
)
_OPTIONAL_FIELDS = ("research_notes", "test_corpus", "execution_log")
_ALL_FIELDS = frozenset(_REQUIRED_FIELDS + _OPTIONAL_FIELDS)
PROOF_VALIDITY = "NOT_VERIFIED"
THEOREM_RESOLUTION = "NOT_ASSESSED"


def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is required")


def _sha(value: str, field: str) -> None:
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(f"{field} must be lowercase SHA-256")


def canonical_bytes(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(value: object) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


@dataclass(frozen=True)
class ProofArtifactBundle:
    bundle_id: str
    problem_id: str
    candidate_id: str
    statement_version: int
    artifact_digests: tuple[tuple[str, str], ...]
    execution_receipt_sha256: str
    runner_attestation_receipt_sha256: str | None = None
    institution_id: str = ""
    reviewer_id: str = ""

    def validate(self) -> "ProofArtifactBundle":
        for name in ("bundle_id", "problem_id", "candidate_id"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be a positive integer")
        if not isinstance(self.artifact_digests, tuple):
            raise ValueError("artifact_digests must be a tuple")
        names = [name for name, _ in self.artifact_digests]
        if len(names) != len(set(names)):
            raise ValueError("duplicate artifact field")
        if set(names) - _ALL_FIELDS:
            raise ValueError("unsupported artifact field")
        if not set(_REQUIRED_FIELDS).issubset(names):
            raise ValueError("all required artifact digests must be supplied")
        for name, value in self.artifact_digests:
            if not isinstance(name, str):
                raise ValueError("artifact field names must be strings")
            _sha(value, name)
        _sha(self.execution_receipt_sha256, "execution_receipt_sha256")
        if self.runner_attestation_receipt_sha256 is not None:
            _sha(self.runner_attestation_receipt_sha256, "runner_attestation_receipt_sha256")
        return self

    @property
    def artifact_map(self) -> dict[str, str]:
        self.validate()
        return dict(self.artifact_digests)

    @property
    def bundle_sha256(self) -> str:
        self.validate()
        return digest(asdict(self))


@dataclass(frozen=True)
class ArtifactFieldComparison:
    field: str
    left_sha256: str | None
    right_sha256: str | None
    status: str


@dataclass(frozen=True)
class ProofArtifactComparison:
    left_bundle_sha256: str
    right_bundle_sha256: str
    problem_id: str
    candidate_ids: tuple[str, str]
    statement_versions: tuple[int, int]
    field_comparisons: tuple[ArtifactFieldComparison, ...]
    identical_fields: tuple[str, ...]
    differing_fields: tuple[str, ...]
    missing_fields: tuple[str, ...]
    execution_receipts_identical: bool
    runner_attestations_identical: bool | None
    statement_byte_identical: bool
    formal_statement_byte_identical: bool
    kernel_result_byte_identical: bool
    semantic_equivalence: str
    decision: str
    blockers: tuple[str, ...]
    comparison_sha256: str
    proof_validity: str = PROOF_VALIDITY
    theorem_resolution: str = THEOREM_RESOLUTION
    claim_state_mutated: bool = False


def compare_proof_artifacts(left: ProofArtifactBundle,
                            right: ProofArtifactBundle) -> ProofArtifactComparison:
    left.validate()
    right.validate()
    blockers: list[str] = []
    if left.problem_id != right.problem_id:
        blockers.append("PROBLEM_ID_MISMATCH")
    lm, rm = left.artifact_map, right.artifact_map
    comparisons = []
    identical, differing, missing = [], [], []
    for field in _REQUIRED_FIELDS + _OPTIONAL_FIELDS:
        lv, rv = lm.get(field), rm.get(field)
        if lv is None or rv is None:
            status = "MISSING_ON_LEFT" if lv is None and rv is not None else (
                "MISSING_ON_RIGHT" if rv is None and lv is not None else "MISSING_BOTH")
            missing.append(field)
        elif lv == rv:
            status = "BYTE_IDENTICAL"
            identical.append(field)
        else:
            status = "DIGEST_DIFFERENT"
            differing.append(field)
        comparisons.append(ArtifactFieldComparison(field, lv, rv, status))

    if lm.get("statement") != rm.get("statement"):
        blockers.append("STATEMENT_ARTIFACT_MISMATCH")
    if lm.get("formal_statement") != rm.get("formal_statement"):
        blockers.append("FORMAL_STATEMENT_ARTIFACT_MISMATCH")
    if left.statement_version != right.statement_version:
        blockers.append("STATEMENT_VERSION_MISMATCH")
    if left.execution_receipt_sha256 != right.execution_receipt_sha256:
        blockers.append("EXECUTION_RECEIPTS_DIFFER")
    if left.runner_attestation_receipt_sha256 is None or right.runner_attestation_receipt_sha256 is None:
        runner_same = None
    else:
        runner_same = left.runner_attestation_receipt_sha256 == right.runner_attestation_receipt_sha256
    if runner_same is False:
        blockers.append("RUNNER_ATTESTATIONS_DIFFER")

    # A formal statement digest is a byte-level comparison, not semantic theorem equivalence.
    statement_same = lm.get("statement") == rm.get("statement")
    formal_same = lm.get("formal_statement") == rm.get("formal_statement")
    kernel_same = lm.get("kernel_result") == rm.get("kernel_result")
    required_missing = set(missing).intersection(_REQUIRED_FIELDS)\n    decision = "ARTIFACTS_BYTE_IDENTICAL" if not differing and not required_missing and not blockers else (
        "ARTIFACTS_DIFFER_OR_INCOMPLETE")
    fields = dict(
        left_bundle_sha256=left.bundle_sha256, right_bundle_sha256=right.bundle_sha256,
        problem_id=left.problem_id if left.problem_id == right.problem_id else "MISMATCH",
        candidate_ids=(left.candidate_id, right.candidate_id),
        statement_versions=(left.statement_version, right.statement_version),
        field_comparisons=tuple(comparisons), identical_fields=tuple(identical),
        differing_fields=tuple(differing), missing_fields=tuple(missing),
        execution_receipts_identical=left.execution_receipt_sha256 == right.execution_receipt_sha256,
        runner_attestations_identical=runner_same,
        statement_byte_identical=statement_same,
        formal_statement_byte_identical=formal_same,
        kernel_result_byte_identical=kernel_same,
        semantic_equivalence="NOT_ASSESSED",
        decision=decision, blockers=tuple(dict.fromkeys(blockers)),
        comparison_sha256="", proof_validity=PROOF_VALIDITY,
        theorem_resolution=THEOREM_RESOLUTION, claim_state_mutated=False,
    )
    report = ProofArtifactComparison(**{**fields, "comparison_sha256": digest(
        {k: v for k, v in fields.items() if k != "comparison_sha256"})})
    validate_comparison(report)
    return report


def validate_comparison(report: ProofArtifactComparison) -> bool:
    if not isinstance(report, ProofArtifactComparison):
        raise ValueError("ProofArtifactComparison required")
    payload = {k: v for k, v in asdict(report).items() if k != "comparison_sha256"}
    if digest(payload) != report.comparison_sha256:
        raise ValueError("comparison digest mismatch")
    if report.semantic_equivalence != "NOT_ASSESSED":
        raise ValueError("semantic equivalence cannot be inferred by artifact comparison")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
            PROOF_VALIDITY, THEOREM_RESOLUTION, False):
        raise ValueError("proof state promotion forbidden")
    return True


def compare_portfolio_artifacts(pairs: Mapping[str, tuple[ProofArtifactBundle, ProofArtifactBundle]]) -> dict:
    """Compare explicitly supplied pairs; never fabricate missing dossier inputs."""
    if not isinstance(pairs, Mapping):
        raise ValueError("pairs must be a mapping")
    results = {}
    for problem_id, pair in pairs.items():
        _required(problem_id, "problem_id")
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError("each portfolio item must be a pair of bundles")
        report = compare_proof_artifacts(pair[0], pair[1])
        if report.problem_id != problem_id:
            raise ValueError("portfolio key does not match bundle problem")
        results[problem_id] = report
    return results
