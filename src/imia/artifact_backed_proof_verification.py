"""Byte-backed proof artifact inspection and conservative Lean conformance checks.

This module verifies supplied bytes against declared digests, inventories selected
Lean source constructs, checks dependency closure, and binds replay manifests to
the exact artifacts. It is not a Lean parser, elaborator, kernel, or semantic
proof checker. Static inventories are conservative signals requiring human review.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

SHA = re.compile(r"^[0-9a-f]{64}$")
DECL = re.compile(r"(?m)^\\s*(?:theorem|lemma|def)\\s+([A-Za-z_][A-Za-z0-9_'.]*)")
IMPORT = re.compile(r"(?m)^\\s*import\\s+([A-Za-z_][A-Za-z0-9_'.]*)")
AXIOM = re.compile(r"(?m)^\\s*axiom\\s+([A-Za-z_][A-Za-z0-9_'.]*)")
PLACEHOLDER = re.compile(r"\\b(?:sorry|admit)\\b")

def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def _digest(value: object) -> str:
    return _sha(json.dumps(value, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False, allow_nan=False).encode("utf-8"))

def _required(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")

def _valid_sha(value: str) -> bool:
    return isinstance(value, str) and SHA.fullmatch(value) is not None

@dataclass(frozen=True)
class ProofArtifactSpec:
    artifact_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_text: str
    statement_sha256: str
    source_path: str
    source_sha256: str
    declaration_name: str
    expected_imports: tuple[str, ...]
    expected_axioms: tuple[str, ...]
    registered_assumptions: tuple[str, ...]
    dependency_artifact_ids: tuple[str, ...]
    reviewed_proposition_sha256: str
    reviewer_id: str
    review_attestation: str

    def validate(self) -> None:
        for name in ("artifact_id", "problem_id", "statement_id", "statement_text",
                     "source_path", "declaration_name", "reviewer_id", "review_attestation"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be a positive integer")
        for name in ("statement_sha256", "source_sha256", "reviewed_proposition_sha256"):
            if not _valid_sha(getattr(self, name)):
                raise ValueError(name + " must be lowercase SHA-256")
        if _sha(self.statement_text.encode("utf-8")) != self.statement_sha256:
            raise ValueError("statement text does not match statement_sha256")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_'.]*", self.declaration_name):
            raise ValueError("declaration_name is malformed")
        for field in (self.expected_imports, self.expected_axioms,
                      self.registered_assumptions, self.dependency_artifact_ids):
            if not isinstance(field, tuple) or any(not isinstance(x, str) or not x.strip() for x in field):
                raise ValueError("inventory and dependency fields must be tuples of non-empty strings")
            if len(field) != len(set(field)):
                raise ValueError("inventory and dependency entries must be unique")
        if self.artifact_id in self.dependency_artifact_ids:
            raise ValueError("artifact cannot depend on itself")

@dataclass(frozen=True)
class LeanSourceInventory:
    declaration_names: tuple[str, ...]
    imports: tuple[str, ...]
    axiom_names: tuple[str, ...]
    placeholder_tokens: tuple[str, ...]
    inventory_sha256: str

@dataclass(frozen=True)
class ArtifactAssessment:
    artifact_id: str
    status: str
    actual_source_sha256: str
    statement_sha256: str
    inventory: LeanSourceInventory
    missing_imports: tuple[str, ...]
    unexpected_imports: tuple[str, ...]
    missing_axioms: tuple[str, ...]
    unexpected_axioms: tuple[str, ...]
    missing_dependencies: tuple[str, ...]
    blockers: tuple[str, ...]
    assessment_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False

@dataclass(frozen=True)
class ReplayArtifactManifest:
    replay_id: str
    artifact_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    source_sha256: str
    statement_sha256: str
    lean_version: str
    kernel_version: str
    kernel_binary_sha256: str
    project_manifest_sha256: str
    execution_result_sha256: str
    kernel_outcome: str

    def validate(self) -> None:
        for name in ("replay_id", "artifact_id", "problem_id", "statement_id",
                     "lean_version", "kernel_version", "kernel_outcome"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        for name in ("source_sha256", "statement_sha256", "kernel_binary_sha256",
                     "project_manifest_sha256", "execution_result_sha256"):
            if not _valid_sha(getattr(self, name)):
                raise ValueError(name + " must be lowercase SHA-256")
        if self.kernel_outcome not in {"KERNEL_ACCEPTED", "KERNEL_REJECTED", "KERNEL_ERROR"}:
            raise ValueError("unsupported kernel outcome")

@dataclass(frozen=True)
class ReplayArtifactAssessment:
    replay_id: str
    status: str
    manifest_sha256: str
    artifact_id: str
    blockers: tuple[str, ...]
    assessment_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False

def inspect_lean_source(spec: ProofArtifactSpec, source_bytes: bytes) -> ArtifactAssessment:
    """Hash and conservatively inventory the actual bytes supplied by the caller."""
    spec.validate()
    if not isinstance(source_bytes, bytes) or not source_bytes:
        raise ValueError("non-empty source_bytes are required")
    actual = _sha(source_bytes)
    blockers = []
    if actual != spec.source_sha256:
        blockers.append("SOURCE_DIGEST_MISMATCH")
    try:
        text = source_bytes.decode("utf-8")
    except UnicodeDecodeError:
        text = source_bytes.decode("utf-8", errors="replace")
        blockers.append("SOURCE_NOT_VALID_UTF8")
    # Strip ordinary line and block comments for inventory only. Nested block
    # comments and macro syntax require the real Lean parser and are not resolved.
    scrubbed = re.sub(r"/-.*?-/", " ", text, flags=re.S)
    scrubbed = re.sub(r"--[^\\n]*", " ", scrubbed)
    declarations = tuple(sorted(set(DECL.findall(scrubbed))))
    imports = tuple(sorted(set(IMPORT.findall(scrubbed))))
    axioms = tuple(sorted(set(AXIOM.findall(scrubbed))))
    placeholders = tuple(sorted(set(PLACEHOLDER.findall(scrubbed))))
    inventory_payload = {"declaration_names": declarations, "imports": imports,
                         "axiom_names": axioms, "placeholder_tokens": placeholders}
    inventory = LeanSourceInventory(*inventory_payload.values(), _digest(inventory_payload))
    if spec.declaration_name not in declarations:
        blockers.append("DECLARATION_NOT_FOUND")
    missing_imports = tuple(sorted(set(spec.expected_imports) - set(imports)))
    unexpected_imports = tuple(sorted(set(imports) - set(spec.expected_imports)))
    missing_axioms = tuple(sorted(set(spec.expected_axioms) - set(axioms)))
    unexpected_axioms = tuple(sorted(set(axioms) - set(spec.expected_axioms)))
    if missing_imports: blockers.append("EXPECTED_IMPORTS_MISSING")
    if unexpected_imports: blockers.append("UNDECLARED_IMPORTS_PRESENT")
    if missing_axioms: blockers.append("EXPECTED_AXIOMS_MISSING")
    if unexpected_axioms: blockers.append("UNDECLARED_AXIOMS_PRESENT")
    if placeholders: blockers.append("PLACEHOLDER_PROOF_TOKEN_PRESENT")
    payload = {
        "artifact_id": spec.artifact_id, "status": "BLOCKED" if blockers else "STATIC_INVENTORY_CONFORMANT",
        "actual_source_sha256": actual, "statement_sha256": spec.statement_sha256,
        "inventory": asdict(inventory), "missing_imports": missing_imports,
        "unexpected_imports": unexpected_imports, "missing_axioms": missing_axioms,
        "unexpected_axioms": unexpected_axioms, "missing_dependencies": (),
        "blockers": tuple(sorted(set(blockers))), "proof_validity": "NOT_VERIFIED",
        "theorem_resolution": "NOT_ASSESSED", "claim_state_mutated": False,
    }
    return ArtifactAssessment(
        spec.artifact_id, payload["status"], actual, spec.statement_sha256, inventory,
        missing_imports, unexpected_imports, missing_axioms, unexpected_axioms, (),
        payload["blockers"], _digest(payload))

def validate_dependency_closure(specs: Iterable[ProofArtifactSpec]) -> tuple[str, ...]:
    """Return deterministic topological order; reject missing nodes and cycles."""
    rows = tuple(specs)
    by_id = {x.artifact_id: x for x in rows}
    if len(by_id) != len(rows):
        raise ValueError("duplicate artifact_id")
    for item in rows:
        item.validate()
        missing = set(item.dependency_artifact_ids) - set(by_id)
        if missing:
            raise ValueError("missing artifact dependencies: " + ", ".join(sorted(missing)))
    temporary, permanent, order = set(), set(), []
    def visit(node: str) -> None:
        if node in permanent: return
        if node in temporary: raise ValueError("artifact dependency cycle detected")
        temporary.add(node)
        for dep in sorted(by_id[node].dependency_artifact_ids): visit(dep)
        temporary.remove(node)
        permanent.add(node)
        order.append(node)
    for node in sorted(by_id): visit(node)
    return tuple(order)

def verify_replay_artifact(
    manifest_bytes: bytes, *, spec: ProofArtifactSpec, source_bytes: bytes,
    trusted_execution_result_sha256: str, expected_kernel_binary_sha256: str,
    expected_project_manifest_sha256: str,
) -> ReplayArtifactAssessment:
    """Parse canonical JSON bytes and bind all replay fields to inspected source."""
    spec.validate()
    if not isinstance(manifest_bytes, bytes) or not manifest_bytes:
        raise ValueError("manifest_bytes are required")
    if not isinstance(source_bytes, bytes) or not source_bytes:
        raise ValueError("source_bytes are required")
    for name, value in (("trusted_execution_result_sha256", trusted_execution_result_sha256),
                        ("expected_kernel_binary_sha256", expected_kernel_binary_sha256),
                        ("expected_project_manifest_sha256", expected_project_manifest_sha256)):
        if not _valid_sha(value): raise ValueError(name + " must be lowercase SHA-256")
    blockers = []
    try:
        raw = json.loads(manifest_bytes.decode("utf-8"))
        if not isinstance(raw, dict): raise ValueError("manifest must be a JSON object")
        manifest = ReplayArtifactManifest(**raw)
        manifest.validate()
        canonical = json.dumps(asdict(manifest), sort_keys=True, separators=(",", ":"),
                               ensure_ascii=False, allow_nan=False).encode("utf-8")
        if canonical != manifest_bytes:
            blockers.append("MANIFEST_NOT_CANONICAL_JSON")
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
        raise ValueError("invalid replay manifest: " + str(exc)) from exc
    actual_source = _sha(source_bytes)
    bindings = {
        "artifact_id": (manifest.artifact_id, spec.artifact_id),
        "problem_id": (manifest.problem_id, spec.problem_id),
        "statement_id": (manifest.statement_id, spec.statement_id),
        "statement_version": (manifest.statement_version, spec.statement_version),
        "source_sha256": (manifest.source_sha256, actual_source),
        "statement_sha256": (manifest.statement_sha256, spec.statement_sha256),
        "execution_result_sha256": (manifest.execution_result_sha256, trusted_execution_result_sha256),
        "kernel_binary_sha256": (manifest.kernel_binary_sha256, expected_kernel_binary_sha256),
        "project_manifest_sha256": (manifest.project_manifest_sha256, expected_project_manifest_sha256),
    }
    for field, (actual, expected) in bindings.items():
        if actual != expected: blockers.append("REPLAY_BINDING_MISMATCH:" + field)
    if actual_source != spec.source_sha256: blockers.append("SOURCE_DIGEST_MISMATCH")
    if manifest.kernel_outcome != "KERNEL_ACCEPTED": blockers.append("KERNEL_OUTCOME_NOT_ACCEPTED")
    status = "REPLAY_ARTIFACT_BOUND_REQUIRES_EXTERNAL_PROOF_REVIEW" if not blockers else "REPLAY_ARTIFACT_BLOCKED"
    payload = {"replay_id": manifest.replay_id, "status": status,
               "manifest_sha256": _sha(manifest_bytes), "artifact_id": spec.artifact_id,
               "blockers": tuple(sorted(set(blockers))), "proof_validity": "NOT_VERIFIED",
               "claim_state_mutated": False}
    return ReplayArtifactAssessment(manifest.replay_id, status, _sha(manifest_bytes),
                                    spec.artifact_id, payload["blockers"], _digest(payload))

def validate_artifact_assessment(report: ArtifactAssessment) -> None:
    if not isinstance(report, ArtifactAssessment): raise ValueError("ArtifactAssessment required")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("artifact inspection cannot promote theorem state")
    payload = {
        "artifact_id": report.artifact_id, "status": report.status,
        "actual_source_sha256": report.actual_source_sha256,
        "statement_sha256": report.statement_sha256, "inventory": asdict(report.inventory),
        "missing_imports": report.missing_imports, "unexpected_imports": report.unexpected_imports,
        "missing_axioms": report.missing_axioms, "unexpected_axioms": report.unexpected_axioms,
        "missing_dependencies": report.missing_dependencies, "blockers": report.blockers,
        "proof_validity": report.proof_validity, "theorem_resolution": report.theorem_resolution,
        "claim_state_mutated": report.claim_state_mutated,
    }
    if _digest(payload) != report.assessment_sha256: raise ValueError("artifact assessment digest mismatch")
