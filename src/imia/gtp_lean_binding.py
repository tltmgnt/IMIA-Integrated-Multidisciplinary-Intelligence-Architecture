"""Bind reviewed GTP theorem contracts to the existing Lean sublemma runner.

This adapter validates provenance and exact input bindings. It does not infer
semantic equivalence between natural-language and Lean propositions.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from imia.lean_sublemma_runner import SPEC_SCHEMA, verify_sublemma
from imia.theorem_contract import canonical_theorem_json, validate_theorem_spec

GTP_BINDING_SCHEMA = "imia.gtp.reviewed-lean-binding.v1"
_IMPORT = re.compile(r"^\s*import\s+(.+?)\s*$", re.MULTILINE)
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_'.]*$")


def _digest(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _imports(source_text: str) -> list[str]:
    found: list[str] = []
    for line in _IMPORT.findall(source_text):
        found.extend(part for part in line.split() if part)
    return found


def _assumptions(specification: Mapping[str, Any]) -> list[dict[str, str]]:
    return [
        {
            "id": item["id"],
            "text": item.get("statement", item.get("text", "")),
        }
        for item in specification.get("assumptions", [])
    ]


def _review_errors(binding: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    for field in ("specification_id", "reviewer", "reviewed_at", "review_attestation"):
        value = binding.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{field} must be a non-empty string")
    if isinstance(binding.get("review_attestation"), str) and len(
        binding["review_attestation"].strip()
    ) < 20:
        errors.append("review_attestation must attest statement/source correspondence")
    if isinstance(binding.get("reviewed_at"), str):
        try:
            datetime.fromisoformat(binding["reviewed_at"].replace("Z", "+00:00"))
        except ValueError:
            errors.append("reviewed_at must be ISO-8601")
    if not isinstance(binding.get("theorem_name"), str) or not _IDENT.fullmatch(
        binding.get("theorem_name", "")
    ):
        errors.append("theorem_name is not a valid Lean identifier")
    source_path = binding.get("source_path")
    if not isinstance(source_path, str) or not source_path.strip():
        errors.append("source_path must be a non-empty project-relative path")
    elif (
        Path(source_path).is_absolute()
        or ".." in Path(source_path).parts
        or Path(source_path).as_posix() != source_path
    ):
        errors.append("source_path must be a normalized safe project-relative path")
    imports = binding.get("imports")
    if not isinstance(imports, list) or any(
        not isinstance(item, str) or not item.strip() for item in imports
    ):
        errors.append("imports must be an array of non-empty module names")
    elif len(imports) != len(set(imports)) or imports != sorted(imports):
        errors.append("imports must be unique and sorted")
    return errors


def build_reviewed_lean_binding(
    theorem_specification: Mapping[str, Any],
    *,
    source_path: str,
    source_text: str,
    theorem_name: str,
    imports: list[str],
    reviewer: str,
    reviewed_at: str,
    review_attestation: str,
    specification_id: str,
) -> dict[str, Any]:
    """Build a runner-compatible manifest after human statement/source review."""
    errors = validate_theorem_spec(theorem_specification)
    if errors:
        raise ValueError("theorem specification is invalid: " + "; ".join(errors))
    if theorem_specification["statement"]["formalization_status"] not in {"REVIEWED", "FORMALIZED"}:
        raise ValueError("theorem statement must be marked REVIEWED before Lean binding")
    for field, value in {
        "source_path": source_path,
        "source_text": source_text,
        "theorem_name": theorem_name,
        "reviewer": reviewer,
        "reviewed_at": reviewed_at,
        "review_attestation": review_attestation,
        "specification_id": specification_id,
    }.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
    if source_path.startswith("/") or ".." in Path(source_path).parts:
        raise ValueError("source_path must be a safe project-relative path")
    if not _IDENT.fullmatch(theorem_name):
        raise ValueError("theorem_name is not a valid Lean identifier")
    if len(review_attestation.strip()) < 20:
        raise ValueError("review_attestation must explicitly attest statement/source correspondence")
    try:
        datetime.fromisoformat(reviewed_at.strip().replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("reviewed_at must be ISO-8601") from None
    if not isinstance(imports, list) or any(
        not isinstance(item, str) or not item.strip() for item in imports
    ):
        raise ValueError("imports must be an array of module names")
    declared_imports = [item.strip() for item in imports]
    if len(declared_imports) != len(set(declared_imports)):
        raise ValueError("imports must not contain duplicates")
    actual_imports = _imports(source_text)
    if sorted(actual_imports) != sorted(declared_imports):
        raise ValueError("source import declarations do not exactly match reviewed imports")
    if not source_text.strip():
        raise ValueError("source_text must not be empty")
    if len(source_text.encode("utf-8")) > 512000:
        raise ValueError("source_text exceeds 512000 bytes")

    assumptions = _assumptions(theorem_specification)
    dependencies = list(theorem_specification.get("dependencies", []))
    raw = source_text.encode("utf-8")
    return {
        "schema": SPEC_SCHEMA,
        "gtp_binding_schema": GTP_BINDING_SCHEMA,
        "specification_id": specification_id.strip(),
        "target_claim_id": theorem_specification["theorem_id"],
        "theorem_name": theorem_name,
        "source_path": Path(source_path).as_posix(),
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "proposition": theorem_specification["statement"]["text"],
        "reviewer": reviewer.strip(),
        "reviewed_at": reviewed_at.strip(),
        "review_attestation": review_attestation.strip(),
        "imports": sorted(declared_imports),
        "theorem_contract_sha256": hashlib.sha256(
            canonical_theorem_json(theorem_specification).encode("utf-8")
        ).hexdigest(),
        "assumptions": assumptions,
        "assumptions_sha256": _digest(assumptions),
        "dependencies": dependencies,
        "dependencies_sha256": _digest(dependencies),
        "statement_fidelity_status": "HUMAN_REVIEW_ATTESTED",
        "claim_promotion": False,
        "proof_registry_mutated": False,
    }


def validate_reviewed_lean_binding(
    theorem_specification: Mapping[str, Any],
    binding: Mapping[str, Any],
    *,
    source_text: str,
) -> list[str]:
    """Check contract, review metadata, assumptions, dependencies, source, and imports."""
    errors = validate_theorem_spec(theorem_specification)
    if errors:
        return ["theorem specification invalid: " + "; ".join(errors)]
    if not isinstance(binding, Mapping):
        return ["reviewed Lean binding must be an object"]
    if binding.get("schema") != SPEC_SCHEMA or binding.get("gtp_binding_schema") != GTP_BINDING_SCHEMA:
        return ["unsupported reviewed Lean binding schema"]
    if theorem_specification["statement"].get("formalization_status") not in {"REVIEWED", "FORMALIZED"}:
        errors.append("theorem statement must remain REVIEWED or FORMALIZED")
    errors.extend(_review_errors(binding))
    expected_contract = hashlib.sha256(
        canonical_theorem_json(theorem_specification).encode("utf-8")
    ).hexdigest()
    if binding.get("theorem_contract_sha256") != expected_contract:
        errors.append("theorem contract digest mismatch")
    if binding.get("target_claim_id") != theorem_specification["theorem_id"]:
        errors.append("target claim ID mismatch")
    if binding.get("proposition") != theorem_specification["statement"]["text"]:
        errors.append("bound proposition does not exactly match theorem statement")
    assumptions = _assumptions(theorem_specification)
    dependencies = list(theorem_specification.get("dependencies", []))
    if binding.get("assumptions") != assumptions or binding.get("assumptions_sha256") != _digest(assumptions):
        errors.append("assumption binding mismatch")
    if binding.get("dependencies") != dependencies or binding.get("dependencies_sha256") != _digest(dependencies):
        errors.append("dependency binding mismatch")
    if binding.get("imports") != sorted(_imports(source_text)):
        errors.append("reviewed imports do not match Lean source")
    if binding.get("source_sha256") != hashlib.sha256(source_text.encode("utf-8")).hexdigest():
        errors.append("Lean source digest mismatch")
    if binding.get("statement_fidelity_status") != "HUMAN_REVIEW_ATTESTED":
        errors.append("statement fidelity requires explicit human review")
    if binding.get("claim_promotion") is not False or binding.get("proof_registry_mutated") is not False:
        errors.append("Lean binding cannot promote claims or mutate the proof registry")
    if not isinstance(source_text, str) or not source_text.strip():
        errors.append("Lean source must be non-empty text")
    elif len(source_text.encode("utf-8")) > 512000:
        errors.append("Lean source exceeds 512000 bytes")
    return sorted(set(errors))


def verify_reviewed_theorem_binding(
    theorem_specification: Mapping[str, Any],
    binding: Mapping[str, Any],
    *,
    source_path: str | Path,
    project_dir: str | Path,
    timeout_seconds: int = 120,
) -> dict[str, Any]:
    """Run the existing guarded Lean runner only after all GTP bindings match."""
    source = Path(source_path).read_text(encoding="utf-8")
    errors = validate_reviewed_lean_binding(theorem_specification, binding, source_text=source)
    if errors:
        raise ValueError("reviewed Lean binding rejected: " + "; ".join(errors))
    project = Path(project_dir).resolve(strict=True)
    actual_source = Path(source_path).resolve(strict=True)
    if not actual_source.is_relative_to(project):
        raise ValueError("Lean source must be inside the declared project")
    actual_relative_path = actual_source.relative_to(project).as_posix()
    if binding["source_path"] != actual_relative_path:
        raise ValueError("Lean source path does not match reviewed binding")
    record = verify_sublemma(
        source_path,
        project_dir=project_dir,
        approved_specification=dict(binding),
        timeout_seconds=timeout_seconds,
    )
    record.update({
        "gtp_binding_schema": GTP_BINDING_SCHEMA,
        "theorem_contract_sha256": binding["theorem_contract_sha256"],
        "assumptions_sha256": binding["assumptions_sha256"],
        "dependencies_sha256": binding["dependencies_sha256"],
        "statement_fidelity_status": "HUMAN_REVIEW_ATTESTED_NOT_MACHINE_PROVED",
        "claim_promotion": False,
        "proof_registry_mutated": False,
    })
    return record
