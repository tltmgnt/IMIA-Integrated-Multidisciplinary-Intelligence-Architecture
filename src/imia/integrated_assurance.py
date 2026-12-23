"""M51: provenance and fail-closed evidence gate for the fixed M50 fixture.

A local report is not an attestation of execution. Independent review remains
required; no scientific claims are promoted by this module.
"""
import hashlib
import json
import subprocess
from pathlib import Path

from imia.executable_proof_assurance import run_fixture, sha


def _digest(record):
    return sha(json.dumps(record, sort_keys=True, separators=(",", ":")))


def _version(command, project):
    try:
        p = subprocess.run(command, cwd=project, capture_output=True,
                           text=True, timeout=30, check=False)
        return {"returncode": p.returncode, "stdout": p.stdout.strip(),
                "stderr": p.stderr.strip()}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"returncode": None, "error": str(e)}


def collect_environment(project_dir):
    project = Path(project_dir).resolve(strict=True)
    files = {}
    for name in ("lean-toolchain", "lakefile.lean", "lakefile.toml",
                 "lake-manifest.json"):
        p = project / name
        if p.is_file():
            files[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return {"lean": _version(["lake", "env", "lean", "--version"], project),
            "lake": _version(["lake", "--version"], project),
            "project_files_sha256": files,
            "imported_artifacts": "not_collected"}


def gate(report):
    """Check report completeness, not authenticity or mathematical truth."""
    if not isinstance(report, dict):
        raise ValueError("report required")
    p = dict(report)
    digest = p.pop("evidence_sha256", None)
    if digest != _digest(p):
        raise ValueError("report digest mismatch")
    if p.get("schema") != "imia.integrated-assurance/1.0":
        raise ValueError("unsupported schema")
    if p.get("claim_promoted") is not False:
        raise ValueError("claim promotion prohibited")
    env = p.get("environment", {})
    if any(env.get(k, {}).get("returncode") != 0 or
           not env[k].get("stdout") for k in ("lean", "lake")):
        return "INCOMPLETE_TOOLCHAIN"
    if not env.get("project_files_sha256"):
        return "INCOMPLETE_PROJECT"
    execution = p.get("execution", {})
    if execution.get("classification") != "variant_failed_review_required":
        return "REVIEW_REQUIRED"
    for name in ("baseline", "remove_helper"):
        row = execution.get("results", {}).get(name, {})
        if not row.get("source_sha256") or not row.get("stdout_sha256"):
            return "INCOMPLETE_EXECUTION"
    return "REVIEW_REQUIRED"


def run_integrated(project_dir, timeout_seconds=60):
    env = collect_environment(project_dir)
    execution = run_fixture(project_dir, timeout_seconds)
    report = {"schema": "imia.integrated-assurance/1.0",
              "environment": env, "execution": execution,
              "claim_promoted": False, "logical_necessity_proven": False,
              "independent_reproduction": "not_established"}
    report["gate"] = gate({**report, "evidence_sha256": _digest(report)})
    report["evidence_sha256"] = _digest(report)
    return report
