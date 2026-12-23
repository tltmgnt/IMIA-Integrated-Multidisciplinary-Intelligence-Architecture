"""Milestone 41: reviewed candidate-lemma Lean artifact construction and execution.

This adapter assembles caller-supplied proposition/proof text into a Lean file,
binds it to a reviewed specification, and delegates execution to IMIA's existing
reviewed Lean runner. It does not synthesize proof terms or infer theorem truth.
"""
from __future__ import annotations

from hashlib import sha256
import json
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

from imia.lean_sublemma_runner import SPEC_SCHEMA, verify_sublemma

_SCHEMA = "imia.formal-proof-construction/1.0"
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_'.]*$")
_IMPORT = re.compile(r"^(?:Mathlib(?:\.[A-Za-z_][A-Za-z0-9_']*)*|Std(?:\.[A-Za-z_][A-Za-z0-9_']*)*|Lean(?:\.[A-Za-z_][A-Za-z0-9_']*)*)$")
_SHA = re.compile(r"^[0-9a-f]{64}$")


def _digest(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def build_lean_source(
    *,
    theorem_name: str,
    proposition: str,
    proof_term: str,
    imports: Sequence[str] = ("Mathlib",),
) -> str:
    """Assemble a Lean declaration from caller-supplied formal proposition/proof."""
    if not isinstance(theorem_name, str) or not _NAME.fullmatch(theorem_name):
        raise ValueError("theorem_name must be a qualified Lean identifier")
    if not isinstance(proposition, str) or not proposition.strip():
        raise ValueError("proposition must be nonempty Lean syntax")
    if not isinstance(proof_term, str) or not proof_term.strip():
        raise ValueError("proof_term must be nonempty Lean syntax")
    if len(proposition) > 20000 or len(proof_term) > 200000:
        raise ValueError("proposition or proof term exceeds size limit")
    if not isinstance(imports, (list, tuple)) or not imports:
        raise ValueError("at least one approved import is required")
    if any(not isinstance(item, str) or not _IMPORT.fullmatch(item) for item in imports):
        raise ValueError("imports are restricted to Lean, Std, and Mathlib module names")
    if len(set(imports)) != len(imports):
        raise ValueError("duplicate imports are not allowed")
    if any(token in proof_term for token in ("sorry", "admit", "axiom")):
        raise ValueError("proof term contains a forbidden proof escape or axiom declaration")
    lines = [f"import {item}" for item in imports]
    lines.extend(["", f"theorem {theorem_name} : {proposition.strip()} := {proof_term.strip()}", ""])
    source = "\n".join(lines)
    if len(source.encode("utf-8")) > 512000:
        raise ValueError("generated Lean source exceeds 512000 bytes")
    return source


def construct_and_verify_candidate(
    *,
    candidate: Mapping[str, Any],
    theorem_name: str,
    lean_proposition: str,
    proof_term: str,
    reviewed_specification: Mapping[str, Any],
    project_dir: str | Path,
    artifact_relative_path: str,
    imports: Sequence[str] = ("Mathlib",),
    timeout_seconds: int = 120,
) -> dict[str, Any]:
    """Create a reviewed-spec-bound Lean artifact and run existing Lean verifier.

    The caller must supply a reviewer-approved manifest. Artifact creation uses
    exclusive mode (never overwrites). The runner executes trusted project code
    and is not sandboxed; use only a controlled project/environment.
    """
    if not isinstance(candidate, Mapping):
        raise ValueError("candidate must be a mapping")
    for key in ("candidate_id", "problem_id", "statement", "proof_strategy"):
        if not isinstance(candidate.get(key), str) or not candidate[key].strip():
            raise ValueError(f"candidate.{key} is required")
    if not isinstance(reviewed_specification, Mapping):
        raise ValueError("reviewed_specification must be a mapping")
    spec = dict(reviewed_specification)
    if spec.get("schema") != SPEC_SCHEMA:
        raise ValueError("reviewed specification schema mismatch")
    if spec.get("theorem_name") != theorem_name or spec.get("proposition") != lean_proposition:
        raise ValueError("reviewed specification must match theorem name and exact proposition")
    if not isinstance(spec.get("review_attestation"), str) or len(spec["review_attestation"].strip()) < 20:
        raise ValueError("reviewer statement/source correspondence attestation is required")
    if not isinstance(artifact_relative_path, str) or not artifact_relative_path.strip():
        raise ValueError("artifact_relative_path is required")
    relative = Path(artifact_relative_path)
    if relative.is_absolute() or ".." in relative.parts or relative.suffix != ".lean":
        raise ValueError("artifact path must be a relative .lean path without traversal")

    source_text = build_lean_source(
        theorem_name=theorem_name, proposition=lean_proposition,
        proof_term=proof_term, imports=imports,
    )
    raw = source_text.encode("utf-8")
    source_hash = _digest(raw)
    if spec.get("source_path") != relative.as_posix():
        raise ValueError("reviewed specification source_path does not match artifact path")
    if spec.get("source_sha256") != source_hash:
        raise ValueError("reviewed specification source_sha256 does not match generated artifact")

    project = Path(project_dir).expanduser().resolve(strict=True)
    if not (project / "lakefile.lean").is_file():
        raise ValueError("project_dir must contain lakefile.lean")
    destination = (project / relative).resolve()
    if not destination.is_relative_to(project):
        raise ValueError("artifact path resolves outside project")
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        with destination.open("xb") as handle:
            handle.write(raw)
    except FileExistsError as exc:
        raise FileExistsError("refusing to overwrite an existing Lean artifact") from exc

    try:
        execution = verify_sublemma(
            destination, project_dir=project,
            approved_specification=spec,
            timeout_seconds=timeout_seconds,
        )
    except Exception:
        # Preserve the exact generated source for audit even when verification
        # cannot start; caller can inspect/remove it explicitly.
        raise

    payload = {
        "schema": _SCHEMA,
        "candidate_binding": {
            "candidate_id": candidate["candidate_id"],
            "problem_id": candidate["problem_id"],
            "candidate_statement": candidate["statement"],
            "proof_strategy": candidate["proof_strategy"],
        },
        "formalization": {
            "theorem_name": theorem_name,
            "lean_proposition": lean_proposition,
            "proposition_sha256": _digest(lean_proposition.encode("utf-8")),
            "source_path": relative.as_posix(),
            "source_sha256": source_hash,
            "imports": list(imports),
        },
        "reviewed_specification": {
            "specification_id": spec["specification_id"],
            "reviewer": spec["reviewer"],
            "reviewed_at": spec["reviewed_at"],
            "review_attestation_present": True,
        },
        "execution": execution,
        "governance": {
            "proof_term_generated_by_this_module": False,
            "lean_execution_sandboxed": False,
            "candidate_semantic_equivalence_proven": False,
            "claim_promoted": False,
            "millennium_problem_solved": False,
            "independent_reproduction_completed": False,
            "human_review_required": True,
        },
    }
    payload["evidence_sha256"] = _digest(_canonical(payload))
    return payload
