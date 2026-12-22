"""Lean-native semantic/dependency report validation.

Consumes structured output produced by a trusted Lean 4 inspection adapter.
The adapter is expected to obtain declaration types, axiom dependencies,
transitive imports, and build identity from the Lean elaboration environment.
This module validates bindings and policy; it does not itself run Lean or
authenticate the adapter. A passing report is review evidence, not proof truth.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Callable, Iterable

_SHA = re.compile(r"^[0-9a-f]{64}$")

def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()

def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")

def _sha(value, name):
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")

def _normalize_type(value):
    if not isinstance(value, str):
        raise ValueError("declaration_type must be text")
    return " ".join(value.split())

@dataclass(frozen=True)
class LeanSemanticPolicy:
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    declaration_name: str
    expected_declaration_type: str
    allowed_axioms: tuple[str, ...]
    required_imports: tuple[str, ...]
    forbidden_imports: tuple[str, ...]
    expected_source_sha256: str
    expected_project_manifest_sha256: str
    expected_kernel_binary_sha256: str
    expected_lean_version: str
    expected_kernel_version: str

    def validate(self):
        for name in ("problem_id", "statement_id", "declaration_name",
                     "expected_declaration_type", "expected_lean_version",
                     "expected_kernel_version"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        for name in ("statement_sha256", "expected_source_sha256",
                     "expected_project_manifest_sha256", "expected_kernel_binary_sha256"):
            _sha(getattr(self, name), name)
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_'.]*", self.declaration_name):
            raise ValueError("invalid declaration_name")
        for field in (self.allowed_axioms, self.required_imports, self.forbidden_imports):
            if not isinstance(field, tuple) or any(not isinstance(x, str) or not x.strip() for x in field):
                raise ValueError("policy lists must be tuples of non-empty strings")
            if len(field) != len(set(field)):
                raise ValueError("policy lists must not contain duplicates")
        if set(self.required_imports) & set(self.forbidden_imports):
            raise ValueError("an import cannot be both required and forbidden")
        _normalize_type(self.expected_declaration_type)

@dataclass(frozen=True)
class LeanNativeInspection:
    schema: str
    inspection_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    declaration_name: str
    declaration_type: str
    axiom_dependencies: tuple[str, ...]
    transitive_imports: tuple[str, ...]
    unresolved_dependencies: tuple[str, ...]
    lean_version: str
    kernel_version: str
    kernel_binary_sha256: str
    project_manifest_sha256: str
    environment_sha256: str
    runner_id: str
    runner_attestation_sha256: str
    exit_code: int
    report_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "report_sha256"}

    def validate(self):
        for name in ("inspection_id", "problem_id", "statement_id",
                     "declaration_name", "declaration_type", "lean_version",
                     "kernel_version", "runner_id"):
            _required(getattr(self, name), name)
        if self.schema != "imia.lean-native-inspection.v1":
            raise ValueError("unsupported Lean-native inspection schema")
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        if isinstance(self.exit_code, bool) or not isinstance(self.exit_code, int):
            raise ValueError("exit_code must be an integer")
        for name in ("statement_sha256", "source_sha256", "kernel_binary_sha256",
                     "project_manifest_sha256", "environment_sha256",
                     "runner_attestation_sha256"):
            _sha(getattr(self, name), name)
        for field in (self.axiom_dependencies, self.transitive_imports,
                      self.unresolved_dependencies):
            if not isinstance(field, tuple) or any(not isinstance(x, str) or not x.strip() for x in field):
                raise ValueError("inspection dependency fields must be tuples of non-empty strings")
            if len(field) != len(set(field)):
                raise ValueError("inspection dependency fields must be unique")
        if _digest(self.payload()) != self.report_sha256:
            raise ValueError("Lean-native inspection report digest mismatch")

@dataclass(frozen=True)
class LeanSemanticAssessment:
    inspection_id: str
    status: str
    declaration_type_matches: bool
    unexpected_axioms: tuple[str, ...]
    missing_imports: tuple[str, ...]
    forbidden_imports: tuple[str, ...]
    unresolved_dependencies: tuple[str, ...]
    blockers: tuple[str, ...]
    assessment_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False

def seal_lean_native_inspection(**fields):
    """Create a canonical report digest around structured Lean adapter output."""
    fields = dict(fields)
    fields["schema"] = "imia.lean-native-inspection.v1"
    provisional = LeanNativeInspection(**fields, report_sha256="0" * 64)
    report = LeanNativeInspection(**fields, report_sha256=_digest(provisional.payload()))
    report.validate()
    return report

def assess_lean_native_inspection(policy: LeanSemanticPolicy,
                                  report: LeanNativeInspection) -> LeanSemanticAssessment:
    """Compare Lean elaboration/dependency output to an exact reviewed policy."""
    policy.validate()
    report.validate()
    blockers = []
    if (report.problem_id, report.statement_id, report.statement_version,
        report.statement_sha256) != (policy.problem_id, policy.statement_id,
        policy.statement_version, policy.statement_sha256):
        blockers.append("STATEMENT_BINDING_MISMATCH")
    if report.declaration_name != policy.declaration_name:
        blockers.append("DECLARATION_NAME_MISMATCH")
    type_matches = (_normalize_type(report.declaration_type) ==
                    _normalize_type(policy.expected_declaration_type))
    if not type_matches:
        blockers.append("DECLARATION_TYPE_MISMATCH")
    if report.source_sha256 != policy.expected_source_sha256:
        blockers.append("SOURCE_DIGEST_MISMATCH")
    if report.project_manifest_sha256 != policy.expected_project_manifest_sha256:
        blockers.append("PROJECT_MANIFEST_MISMATCH")
    if report.kernel_binary_sha256 != policy.expected_kernel_binary_sha256:
        blockers.append("KERNEL_BINARY_MISMATCH")
    if report.lean_version != policy.expected_lean_version:
        blockers.append("LEAN_VERSION_MISMATCH")
    if report.kernel_version != policy.expected_kernel_version:
        blockers.append("KERNEL_VERSION_MISMATCH")
    unexpected_axioms = tuple(sorted(set(report.axiom_dependencies) - set(policy.allowed_axioms)))
    missing_imports = tuple(sorted(set(policy.required_imports) - set(report.transitive_imports)))
    forbidden_imports = tuple(sorted(set(policy.forbidden_imports) & set(report.transitive_imports)))
    if unexpected_axioms: blockers.append("UNAPPROVED_AXIOM_DEPENDENCY")
    if missing_imports: blockers.append("REQUIRED_IMPORT_MISSING")
    if forbidden_imports: blockers.append("FORBIDDEN_IMPORT_PRESENT")
    if report.unresolved_dependencies: blockers.append("UNRESOLVED_TRANSITIVE_DEPENDENCY")
    if report.exit_code != 0: blockers.append("LEAN_INSPECTION_FAILED")
    status = "LEAN_SEMANTIC_REPORT_CONFORMANT_REQUIRES_EXTERNAL_REVIEW" if not blockers else "LEAN_SEMANTIC_REPORT_BLOCKED"
    payload = {
        "inspection_id": report.inspection_id, "status": status,
        "declaration_type_matches": type_matches,
        "unexpected_axioms": unexpected_axioms, "missing_imports": missing_imports,
        "forbidden_imports": forbidden_imports,
        "unresolved_dependencies": report.unresolved_dependencies,
        "blockers": tuple(sorted(set(blockers))),
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    return LeanSemanticAssessment(report.inspection_id, status, type_matches,
        unexpected_axioms, missing_imports, forbidden_imports,
        report.unresolved_dependencies, payload["blockers"], _digest(payload))

def run_lean_native_inspection(policy: LeanSemanticPolicy, inspector: Callable[[LeanSemanticPolicy], LeanNativeInspection]) -> LeanSemanticAssessment:
    """Invoke a configured Lean-native inspection adapter; never execute a shell here."""
    policy.validate()
    if not callable(inspector):
        raise ValueError("inspector must be a callable trusted Lean adapter")
    report = inspector(policy)
    if not isinstance(report, LeanNativeInspection):
        raise ValueError("inspector must return LeanNativeInspection")
    return assess_lean_native_inspection(policy, report)

def validate_semantic_assessment(assessment: LeanSemanticAssessment):
    if not isinstance(assessment, LeanSemanticAssessment):
        raise ValueError("LeanSemanticAssessment required")
    if (assessment.proof_validity, assessment.theorem_resolution,
        assessment.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("semantic inspection cannot promote theorem state")
    payload = {k: v for k, v in asdict(assessment).items() if k != "assessment_sha256"}
    if _digest(payload) != assessment.assessment_sha256:
        raise ValueError("semantic assessment digest mismatch")
