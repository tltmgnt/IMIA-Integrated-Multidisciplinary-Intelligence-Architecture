"""Reproducible Lean kernel execution and proof-evidence integration.

This module runs the configured Lean executable on an existing source artifact.
A zero exit code is a compiler/kernel check of that encoded Lean declaration in
that environment; it is not proof that the declaration matches an intended claim.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from hashlib import sha256
from pathlib import Path
from typing import Any, Iterable, Mapping

from imia.formal_verification import register_formal_check

_PLACEHOLDER = re.compile(r"\b(?:sorry|admit|admitted)\b")
_DECLARATION = re.compile(r"\b(?:theorem|lemma)\s+([A-Za-z_][A-Za-z0-9_'.]*)")
_AXIOM = re.compile(r"\baxiom\s+([A-Za-z_][A-Za-z0-9_'.]*)")


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _sha(data: bytes) -> str:
    return sha256(data).hexdigest()


def _version(executable: str, timeout: float) -> dict[str, Any]:
    resolved = shutil.which(executable)
    if not resolved:
        return {"available": False, "requested": executable, "path": None, "version": None}
    try:
        result = subprocess.run([resolved, "--version"], capture_output=True, text=True,
                                timeout=timeout, check=False)
        output = (result.stdout + result.stderr).strip()[:4096]
        return {"available": result.returncode == 0, "requested": executable,
                "path": str(Path(resolved).resolve()), "version": output,
                "version_exit_code": result.returncode}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": False, "requested": executable,
                "path": str(Path(resolved).resolve()), "version": None,
                "error": type(exc).__name__}


def detect_toolchains(*, lean: str = "lean", lake: str = "lake",
                      coqc: str = "coqc", z3: str = "z3",
                      timeout: float = 10.0) -> dict[str, Any]:
    """Discover installed formal tools. Only Lean is executed by this milestone."""
    if not 0 < timeout <= 60:
        raise ValueError("timeout must be in (0, 60]")
    return {name: _version(command, timeout) for name, command in
            (("lean", lean), ("lake", lake), ("coq", coqc), ("z3", z3))}


def _dependency_fingerprints(paths: Iterable[str | Path]) -> list[dict[str, str]]:
    items = []
    seen = set()
    for raw in paths:
        path = Path(raw).expanduser().resolve()
        if path in seen:
            raise ValueError(f"duplicate dependency path: {path}")
        seen.add(path)
        if not path.is_file():
            raise FileNotFoundError(f"dependency does not exist: {path}")
        items.append({"path": str(path), "sha256": _sha(path.read_bytes())})
    return sorted(items, key=lambda item: item["path"])


def verify_lean_artifact(
    proof_path: str | Path,
    *,
    theorem_name: str,
    claim_id: str,
    registry: Any = None,
    evidence_id: str | None = None,
    dependency_paths: Iterable[str | Path] = (),
    lean: str = "lean",
    timeout: float = 30.0,
    repository_commit: str | None = None,
) -> dict[str, Any]:
    """Compile one Lean file and return a digest-bound execution/evidence record.

    The source must declare theorem_name and may not contain sorry/admit/admitted.
    Dependencies are fingerprinted for provenance; callers must ensure their Lean
    project/import environment actually resolves to those exact dependency files.
    """
    if not 0 < timeout <= 300:
        raise ValueError("timeout must be in (0, 300]")
    if not isinstance(theorem_name, str) or not theorem_name.strip():
        raise ValueError("theorem_name must be non-empty")
    if not isinstance(claim_id, str) or not claim_id.strip():
        raise ValueError("claim_id must be non-empty")
    path = Path(proof_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"proof artifact does not exist: {path}")
    source_bytes = path.read_bytes()
    try:
        source = source_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Lean source must be UTF-8") from exc

    declarations = set(_DECLARATION.findall(source))
    if theorem_name not in declarations:
        raise ValueError("requested theorem declaration not found in source")
    placeholders = _PLACEHOLDER.findall(source)
    if placeholders:
        raise ValueError("unresolved proof placeholder detected; compilation refused")

    dependencies = _dependency_fingerprints(dependency_paths)
    tools = detect_toolchains(lean=lean)
    lean_info = tools["lean"]
    status, exit_code, stdout, stderr = "NOT_RUN", None, "", ""
    if not lean_info["available"]:
        status = "TOOLCHAIN_UNAVAILABLE"
        stderr = "Lean executable unavailable or version query failed."
    else:
        try:
            completed = subprocess.run(
                [lean_info["path"], str(path)],
                cwd=str(path.parent),
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
                env=os.environ.copy(),
            )
            exit_code = completed.returncode
            stdout = completed.stdout[:16384]
            stderr = completed.stderr[:16384]
            status = "FORMAL_CHECK_PASSED" if exit_code == 0 else "FORMAL_CHECK_FAILED"
        except subprocess.TimeoutExpired as exc:
            status = "TIMEOUT"
            stdout = (exc.stdout or b"").decode("utf-8", "replace")[:16384] if isinstance(exc.stdout, bytes) else str(exc.stdout or "")[:16384]
            stderr = "Lean execution exceeded configured timeout."
        except OSError as exc:
            status = "EXECUTION_ERROR"
            stderr = f"{type(exc).__name__}: {exc}"[:4096]

    compiler_result = {
        "FORMAL_CHECK_PASSED": "success",
        "FORMAL_CHECK_FAILED": "failure",
    }.get(status, "not_run")
    from imia.formal_verification import create_formal_check_record
    base = create_formal_check_record(
        path, theorem_name=theorem_name, theorem_statement=f"Lean declaration: {theorem_name}",
        lean_version=lean_info.get("version") or "unavailable",
        mathlib_revision="caller-project-environment",
        imports=(), axioms=tuple(_AXIOM.findall(source)),
        compiler_result=compiler_result,
        build_command=f"{lean_info.get('path') or lean} {path}",
        repository_commit=repository_commit,
    )
    record = {
        **base,
        "claim_id": claim_id,
        "toolchain_inventory": tools,
        "dependencies": dependencies,
        "source_sha256": _sha(source_bytes),
        "execution": {
            **base["execution"],
            "exit_code": exit_code,
            "runner_status": status,
            "stdout": stdout,
            "stderr": stderr,
            "timeout_seconds": timeout,
            "source_sha256": _sha(source_bytes),
        },
        "assurance_boundary": {
            **base["assurance_boundary"],
            "placeholder_scan_passed": True,
            "dependency_environment_binding_verified": False,
            "execution_sandboxed": False,
            "compiler_exit_zero_is_not_claim_acceptance": True,
        },
    }
    if registry is not None:
        if not evidence_id:
            raise ValueError("evidence_id is required when registry is supplied")
        record["registry_result"] = "ATTACHED"
        updated = register_formal_check(registry, claim_id, record, evidence_id=evidence_id)
        record["updated_registry"] = updated.to_dict()
    record["record_sha256"] = _sha(_canonical(record))
    return record


def verify_record_integrity(record: Mapping[str, Any]) -> dict[str, Any]:
    """Recheck source/dependency fingerprints and the immutable record digest."""
    if not isinstance(record, Mapping):
        return {"valid": False, "errors": ["record must be a mapping"]}
    payload = dict(record)
    claimed = payload.pop("record_sha256", None)
    errors = []
    try:
        if not isinstance(claimed, str) or _sha(_canonical(payload)) != claimed:
            errors.append("record digest mismatch")
    except (TypeError, ValueError):
        errors.append("record is not canonical JSON")
    artifact = record.get("proof_artifact", {})
    source_path = artifact.get("path") if isinstance(artifact, Mapping) else None
    if not source_path or not Path(source_path).is_file():
        errors.append("proof source missing")
    elif _sha(Path(source_path).read_bytes()) != record.get("source_sha256"):
        errors.append("proof source fingerprint changed")
    for dependency in record.get("dependencies", []):
        path = Path(dependency["path"])
        if not path.is_file() or _sha(path.read_bytes()) != dependency["sha256"]:
            errors.append(f"dependency fingerprint changed: {path}")
    return {"valid": not errors, "errors": errors, "record_sha256": claimed}


def reverify_lean_artifact(record: Mapping[str, Any], *, lean: str = "lean",
                           timeout: float = 30.0) -> dict[str, Any]:
    """Re-run the exact recorded source and compare toolchain/source fingerprints."""
    integrity = verify_record_integrity(record)
    if not integrity["valid"]:
        return {"reproduced": False, "integrity": integrity,
                "reason": "record integrity check failed"}
    execution = record.get("execution", {})
    if execution.get("formal_check_status") != "FORMAL_CHECK_PASSED":
        return {"reproduced": False, "integrity": integrity,
                "reason": "only previously successful records can be reproduced"}
    rerun = verify_lean_artifact(
        record["proof_artifact"]["path"],
        theorem_name=record["theorem_name"],
        claim_id=record["claim_id"],
        dependency_paths=[item["path"] for item in record.get("dependencies", [])],
        lean=lean, timeout=timeout,
        repository_commit=execution.get("repository_commit"),
    )
    reproduced = (
        rerun["execution"]["formal_check_status"] == "FORMAL_CHECK_PASSED"
        and rerun["source_sha256"] == record["source_sha256"]
        and rerun["toolchain_inventory"]["lean"]["version"]
            == record["toolchain_inventory"]["lean"]["version"]
        and rerun["dependencies"] == record.get("dependencies", [])
    )
    return {"reproduced": reproduced, "integrity": integrity,
            "rerun_status": rerun["execution"]["formal_check_status"],
            "rerun_record_sha256": rerun["record_sha256"]}
