#!/usr/bin/env python3
"""Deterministic E14/E15 gate orchestrator.

Runs the same bounded, non-destructive checks as the E14 workflow, binds every
receipt to one Git HEAD, skips dependent gates after failure, and writes a
machine-readable dossier. It does not repair source, authenticate agents,
dispatch taxonomy handlers, or claim mathematical validity.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[1]
LEAN_ROOT = ROOT / "formal" / "lean"


@dataclass
class GateResult:
    gate_id: str
    command: list[str]
    cwd: str
    status: str
    exit_code: int | None
    stdout_sha256: str
    stderr_sha256: str
    duration_ms: int
    reason: str | None = None
    stdout_artifact: str | None = None
    stderr_artifact: str | None = None
    dependencies: list[str] = field(default_factory=list)


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            check=False)
    if result.returncode:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def run_gate(gate_id: str, command: Sequence[str], cwd: Path,
             env: dict[str, str] | None = None) -> tuple[GateResult, str, str]:
    start = time.monotonic()
    try:
        proc = subprocess.run(list(command), cwd=cwd, env=env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              check=False, timeout=1800)
        stdout, stderr = proc.stdout, proc.stderr
        code = proc.returncode
        status = "PASS" if code == 0 else "FAIL"
        reason = None if code == 0 else "command exited non-zero"
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        code, status, reason = None, "TIMEOUT", "command exceeded 1800-second gate limit"
    except OSError as exc:
        stdout, stderr = "", str(exc)
        code, status, reason = 127, "FAIL", "command could not be started"
    return GateResult(
        gate_id=gate_id, command=list(command), cwd=str(cwd.relative_to(ROOT)),
        status=status, exit_code=code,
        stdout_sha256=hashlib.sha256(stdout.encode()).hexdigest(),
        stderr_sha256=hashlib.sha256(stderr.encode()).hexdigest(),
        duration_ms=int((time.monotonic() - start) * 1000), reason=reason,
    ), stdout, stderr



def verify_fixture_output(log_path: Path) -> None:
    output = log_path.read_text(encoding="utf-8")
    required = [
        '"declaration":"IMIA.Assurance.E14Fixture.fixtureAxiom"',
        '"declaration_is_axiom":true',
        '"declaration":"IMIA.Assurance.E14Fixture.fixtureTheorem"',
        '"type":"True"',
        '"module":"IMIA.Assurance.E14DependencyAuditFixture"',
        '"source_range"', '"selection_start"', '"transitive_dependencies"',
        '"axioms":["IMIA.Assurance.E14Fixture.fixtureAxiom"]',
        '"declaration":"IMIA.Assurance.E14Fixture.fixtureQuantified"',
        '"declaration":"IMIA.Assurance.E14Fixture.fixtureNoncomputable"',
        '"type":"Nat"', '"unresolved_dependencies":[]',
    ]
    missing = [marker for marker in required if marker not in output]
    if missing:
        raise ValueError("fixture exporter output missing required markers: " + ", ".join(missing))


def verify_scope(log_path: Path, report_path: Path) -> tuple[bool, str]:
    records, summaries = [], []
    for line in log_path.read_text(encoding="utf-8").splitlines():
        if "IMIA_DEPS " in line:
            records.append(json.loads(line.split("IMIA_DEPS ", 1)[1]))
        if "IMIA_SCOPE " in line:
            summaries.append(json.loads(line.split("IMIA_SCOPE ", 1)[1]))
    if len(summaries) != 1:
        raise ValueError(f"expected one scope summary, found {len(summaries)}")
    summary = summaries[0]
    if summary.get("schema") != "imia.lean.declaration-scope.v1":
        raise ValueError("unsupported declaration-scope schema")
    names = [row.get("declaration") for row in records]
    if any(not isinstance(name, str) or not name for name in names):
        raise ValueError("missing declaration identity")
    if len(names) != len(set(names)):
        raise ValueError("duplicate exported declaration")
    raw_modules = summary.get("modules")
    imported_modules = summary.get("imported_modules")
    if not isinstance(raw_modules, list) or any(not isinstance(item, str) or not item for item in raw_modules):
        raise ValueError("declaration modules must be a string array")
    if len(raw_modules) != len(set(raw_modules)):
        raise ValueError("duplicate declaration module")
    if not isinstance(imported_modules, list) or any(not isinstance(item, str) or not item for item in imported_modules):
        raise ValueError("imported modules must be a string array")
    if len(imported_modules) != len(set(imported_modules)):
        raise ValueError("duplicate imported module")
    modules = set(raw_modules)
    imported = set(imported_modules)
    if not modules <= imported:
        raise ValueError("declaration module is absent from Lean imported-module graph")
    observed = {row.get("module") for row in records}
    skipped = summary.get("skipped_declarations")
    if not isinstance(skipped, list):
        raise ValueError("source-range exclusions must be an array")
    skipped_modules = {row.get("module") for row in skipped if isinstance(row, dict)}
    if observed | skipped_modules != modules:
        raise ValueError("module coverage differs from exported plus excluded declarations")
    root_imports = set()
    import_text = (LEAN_ROOT / "IMIA.lean").read_text(encoding="utf-8")
    import_text = import_text.replace("\r\n", "\n")
    import re
    root_imports = set(re.findall(r"^import (IMIA(?:\.[A-Za-z0-9_]+)+)\s*$", import_text, re.M))
    if root_imports - imported:
        missing = sorted(root_imports - imported)
        raise ValueError("aggregate root imports absent from Lean imported-module graph: " + ", ".join(missing))
    skipped_names = [row.get("declaration") for row in skipped if isinstance(row, dict)]
    if len(skipped_names) != len(skipped) or any(not isinstance(name, str) or not name for name in skipped_names):
        raise ValueError("malformed source-range exclusion identity")
    if len(skipped_names) != len(set(skipped_names)):
        raise ValueError("duplicate source-range exclusion")
    if any(row.get("exclusion_reason") != "LEAN_SOURCE_RANGE_UNAVAILABLE" for row in skipped):
        raise ValueError("source-range exclusion lacks explicit policy reason")
    if any(row.get("module") not in modules for row in skipped):
        raise ValueError("exclusion references module outside scope")
    if set(names) & set(skipped_names):
        raise ValueError("declaration both exported and excluded")
    if summary.get("candidate_declarations") != len(records) + len(skipped):
        raise ValueError("candidate accounting mismatch")
    if summary.get("exported_declarations") != len(records):
        raise ValueError("export count mismatch")
    if any(row.get("unresolved_dependencies") for row in records):
        raise ValueError("unresolved declaration dependency")
    report = {
        "schema": "imia.e14.repository-declaration-coverage.v1",
        "source_head": git(ROOT, "rev-parse", "HEAD"),
        "scope": summary["scope"],
        "candidate_declarations": summary["candidate_declarations"],
        "exported_declarations": len(records),
        "modules": sorted(modules),
        "imported_modules": sorted(imported),
        "root_import_modules": sorted(root_imports),
        "coverage": "SOURCE_LOCATED_DECLARATIONS_WITH_EXPLICIT_SOURCE_RANGE_EXCLUSIONS",
        "excluded_without_source_range": len(skipped),
        "mathematical_validity": "NOT_ASSESSED",
    }
    report_path.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return True, json.dumps(report, sort_keys=True)


def execute(artifact_dir: Path, expected_head: str | None = None) -> dict:
    if not isinstance(expected_head, str) or len(expected_head) != 40 or any(ch not in "0123456789abcdef" for ch in expected_head):
        raise RuntimeError("--expected-head must be a full lowercase 40-character commit SHA")
    head_before = git(ROOT, "rev-parse", "HEAD")
    if head_before != expected_head:
        raise RuntimeError(f"checkout SHA mismatch: expected {expected_head}, found {head_before}")
    branch = git(ROOT, "branch", "--show-current")
    if git(ROOT, "status", "--porcelain"):
        raise RuntimeError("working tree must be clean before assurance run")
    if (LEAN_ROOT / "lean-toolchain").read_text(encoding="utf-8").strip() != "leanprover/lean4:v4.37.1":
        raise RuntimeError("Lean toolchain does not match pinned v4.37.1")
    artifact_dir = artifact_dir.resolve()
    artifact_dir.mkdir(parents=True, exist_ok=True)
    inventory = artifact_dir / "e14-source-inventory.json"
    fixture_log = artifact_dir / "e14-dependency-export-smoke.log"
    declarations_log = artifact_dir / "e14-repository-declarations.log"
    scope_report = artifact_dir / "e14-declaration-scope.json"
    results: list[GateResult] = []
    outputs: dict[str, tuple[str, str]] = {}
    failed: set[str] = set()
    gate_env = os.environ.copy()
    gate_env["CARGO_TARGET_DIR"] = str(artifact_dir / "cargo-target")

    gates = [
        ("python_registry", ["python3", "tools/validate_e14_agentic_event_registry.py"], ROOT, []),
        ("python_registry_tests", ["python3", "-m", "unittest", "discover", "-s", "tests", "-p", "test_e14_agentic_event_registry.py", "-v"], ROOT, ["python_registry"]),
        ("python_controller_tests", ["python3", "-m", "unittest", "discover", "-s", "tests", "-p", "test_e14_agentic_controller.py", "-v"], ROOT, ["python_registry_tests"]),
        ("python_taxonomy", ["python3", "tools/validate_e14_master_eventuality_registry.py"], ROOT, ["python_controller_tests"]),
        ("python_taxonomy_tests", ["python3", "-m", "unittest", "discover", "-s", "tests", "-p", "test_e14_master_eventuality_registry.py", "-v"], ROOT, ["python_taxonomy"]),
        ("rust_fmt", ["cargo", "fmt", "--manifest-path", "tools/imia-engineering-agent/Cargo.toml", "--", "--check"], ROOT, []),
        ("rust_tests", ["cargo", "test", "--manifest-path", "tools/imia-engineering-agent/Cargo.toml"], ROOT, ["rust_fmt"]),
        ("rust_taxonomy_audit", ["cargo", "run", "--manifest-path", "tools/imia-engineering-agent/Cargo.toml", "--", "e14-taxonomy-audit", "."], ROOT, ["rust_tests"]),
        ("lean_build", ["lake", "build", "IMIA.DependencyExport", "IMIA.Assurance.E14DependencyAuditFixture"], LEAN_ROOT, ["rust_taxonomy_audit"]),
        ("lean_fixture_export", ["lake", "env", "lean", "IMIA/Assurance/E14DependencyExportSmoke.lean"], LEAN_ROOT, ["lean_build"]),
        ("lean_aggregate_build", ["lake", "build", "IMIA"], LEAN_ROOT, ["lean_fixture_export", "lean_fixture_assertions"]),
        ("lean_repository_export", ["lake", "env", "lean", "IMIA/E14RepositoryAudit.lean"], LEAN_ROOT, ["lean_aggregate_build"]),
        ("inventory_generate", ["cargo", "run", "--manifest-path", "rust/independent_review/Cargo.toml", "--bin", "e14-source-inventory", "--", "formal/lean", str(inventory)], ROOT, ["lean_repository_export", "lean_scope_coverage"]),
        ("inventory_e15_verify", ["cargo", "run", "--manifest-path", "rust/independent_review/Cargo.toml", "--bin", "verify-e15-inventory", "--", str(inventory), "formal/lean"], ROOT, ["inventory_generate"]),
        ("provenance_fixture", ["cargo", "run", "--manifest-path", "rust/independent_review/Cargo.toml", "--bin", "verify-e14-dependency-export", "--", str(fixture_log), str(inventory), "formal/lean"], ROOT, ["inventory_e15_verify"]),
        ("provenance_repository", ["cargo", "run", "--manifest-path", "rust/independent_review/Cargo.toml", "--bin", "verify-e14-dependency-export", "--", str(declarations_log), str(inventory), "formal/lean"], ROOT, ["provenance_fixture"]),
    ]

    for gate_id, command, cwd, dependencies in gates:
        blocked = [dep for dep in dependencies if dep in failed]
        if blocked:
            result = GateResult(gate_id, command, str(cwd.relative_to(ROOT)), "SKIPPED_DEPENDENCY", None, "", "", 0, "failed prerequisites: " + ", ".join(blocked), dependencies=list(dependencies))
            results.append(result)
            failed.add(gate_id)
            continue
        result, out, err = run_gate(gate_id, command, cwd, gate_env)
        result.dependencies = list(dependencies)
        if gate_id == "lean_fixture_export":
            fixture_log.write_text(out + err, encoding="utf-8")
        elif gate_id == "lean_repository_export":
            declarations_log.write_text(out + err, encoding="utf-8")
        stdout_path = artifact_dir / f"{gate_id}.stdout.log"
        stderr_path = artifact_dir / f"{gate_id}.stderr.log"
        stdout_path.write_text(out, encoding="utf-8")
        stderr_path.write_text(err, encoding="utf-8")
        result.stdout_artifact = str(stdout_path)
        result.stderr_artifact = str(stderr_path)
        print(f"[{result.status}] {gate_id} (exit={result.exit_code})", flush=True)
        results.append(result)
        outputs[gate_id] = (out, err)
        if result.status != "PASS":
            failed.add(gate_id)
        if gate_id == "lean_fixture_export" and result.status == "PASS":
            try:
                verify_fixture_output(fixture_log)
            except Exception as exc:
                failed.add("lean_fixture_assertions")
                digest = hashlib.sha256(fixture_log.read_bytes()).hexdigest()
                results.append(GateResult("lean_fixture_assertions", [], str(LEAN_ROOT.relative_to(ROOT)), "FAIL", 1, digest, "", 0, str(exc), str(fixture_log), None, ["lean_fixture_export"]))
            else:
                digest = hashlib.sha256(fixture_log.read_bytes()).hexdigest()
                results.append(GateResult("lean_fixture_assertions", [], str(LEAN_ROOT.relative_to(ROOT)), "PASS", 0, digest, "", 0, None, str(fixture_log), None, ["lean_fixture_export"]))
        if gate_id == "lean_repository_export" and result.status == "PASS":
            try:
                verify_scope(declarations_log, scope_report)
            except Exception as exc:
                failed.add("lean_scope_coverage")
                digest = hashlib.sha256(declarations_log.read_bytes()).hexdigest()
                results.append(GateResult("lean_scope_coverage", [], str(LEAN_ROOT.relative_to(ROOT)), "FAIL", 1, digest, "", 0, str(exc), str(declarations_log), None, ["lean_repository_export"]))
            else:
                digest = hashlib.sha256(scope_report.read_bytes()).hexdigest()
                results.append(GateResult("lean_scope_coverage", [], str(LEAN_ROOT.relative_to(ROOT)), "PASS", 0, digest, "", 0, None, str(scope_report), None, ["lean_repository_export"]))

    present = {row.gate_id for row in results}
    if "lean_fixture_assertions" not in present:
        results.append(GateResult("lean_fixture_assertions", [], str(LEAN_ROOT.relative_to(ROOT)), "SKIPPED_DEPENDENCY", None, "", "", 0, "fixture export did not complete", dependencies=["lean_fixture_export"]))
        failed.add("lean_fixture_assertions")
    if "lean_scope_coverage" not in present:
        results.append(GateResult("lean_scope_coverage", [], str(LEAN_ROOT.relative_to(ROOT)), "SKIPPED_DEPENDENCY", None, "", "", 0, "repository export did not complete", dependencies=["lean_repository_export"]))
        failed.add("lean_scope_coverage")

    head_after = git(ROOT, "rev-parse", "HEAD")
    dirty_after = git(ROOT, "status", "--porcelain", "--untracked-files=all").splitlines()
    head_stable = head_after == head_before and not dirty_after
    if not head_stable:
        failed.add("source_head_stability")
        detail = "HEAD changed during assurance run" if head_after != head_before else "working tree changed during assurance run: " + "; ".join(dirty_after)
        results.append(GateResult("source_head_stability", [], ".", "FAIL", 1, "", "", 0, detail))
    else:
        results.append(GateResult("source_head_stability", [], ".", "PASS", 0, "", "", 0))

    dossier = {
        "schema": "imia.e14.agentic_assurance_dossier.v1",
        "repository": git(ROOT, "remote", "get-url", "origin"),
        "branch": branch,
        "head_sha": head_before,
        "expected_head_sha": expected_head,
        "artifact_dir": str(artifact_dir),
        "head_unchanged": head_stable,
        "scope": "E14 aggregate IMIA Lean declaration export, E15 source inventory, and provenance checks only",
        "mathematical_validity": "NOT_ASSESSED",
        "independent_reproduction": "NOT_PERFORMED_BY_THIS_RUNNER",
        "human_approval": "NOT_REQUESTED_OR_GRANTED",
        "gates": [asdict(row) for row in results],
        "disposition": "BLOCK" if any(row.status != "PASS" for row in results) else "REVALIDATE",
        "acceptance_note": "A local gate run is not independent reproduction or human acceptance; PR CI must independently pass on this exact SHA.",
    }
    return dossier



REQUIRED_DEPENDENCIES = {
    "python_registry": [],
    "python_registry_tests": ["python_registry"],
    "python_controller_tests": ["python_registry_tests"],
    "python_taxonomy": ["python_controller_tests"],
    "python_taxonomy_tests": ["python_taxonomy"],
    "rust_fmt": [],
    "rust_tests": ["rust_fmt"],
    "rust_taxonomy_audit": ["rust_tests"],
    "lean_build": ["rust_taxonomy_audit"],
    "lean_fixture_export": ["lean_build"],
    "lean_fixture_assertions": ["lean_fixture_export"],
    "lean_aggregate_build": ["lean_fixture_export", "lean_fixture_assertions"],
    "lean_repository_export": ["lean_aggregate_build"],
    "lean_scope_coverage": ["lean_repository_export"],
    "inventory_generate": ["lean_repository_export", "lean_scope_coverage"],
    "inventory_e15_verify": ["inventory_generate"],
    "provenance_fixture": ["inventory_e15_verify"],
    "provenance_repository": ["provenance_fixture"],
    "source_head_stability": [],
}


REQUIRED_GATES = {
    "python_registry", "python_registry_tests", "python_controller_tests",
    "python_taxonomy", "python_taxonomy_tests", "rust_fmt", "rust_tests",
    "rust_taxonomy_audit", "lean_build", "lean_fixture_export",
    "lean_fixture_assertions", "lean_aggregate_build", "lean_repository_export",
    "lean_scope_coverage", "inventory_generate", "inventory_e15_verify",
    "provenance_fixture", "provenance_repository", "source_head_stability",
}


def validate_dossier(dossier: dict) -> None:
    """Validate the dossier's own gate coverage, state semantics, and log digests."""
    if dossier.get("schema") != "imia.e14.agentic_assurance_dossier.v1":
        raise ValueError("unsupported assurance dossier schema")
    head = dossier.get("head_sha")
    if not isinstance(head, str) or len(head) != 40 or any(ch not in "0123456789abcdef" for ch in head):
        raise ValueError("dossier must bind a lowercase full Git commit SHA")
    if dossier.get("expected_head_sha") != head:
        raise ValueError("dossier source SHA differs from the expected exact PR head")
    artifact_root_value = dossier.get("artifact_dir")
    if not isinstance(artifact_root_value, str) or not Path(artifact_root_value).is_absolute():
        raise ValueError("dossier must bind an absolute artifact directory")
    artifact_root = Path(artifact_root_value).resolve()
    if not artifact_root.is_dir():
        raise ValueError("dossier artifact directory does not exist")
    head_unchanged = dossier.get("head_unchanged")
    if not isinstance(head_unchanged, bool):
        raise ValueError("dossier must report whether HEAD and working tree stayed stable")
    if dossier.get("mathematical_validity") != "NOT_ASSESSED":
        raise ValueError("this controller cannot make mathematical-validity claims")
    if dossier.get("independent_reproduction") != "NOT_PERFORMED_BY_THIS_RUNNER":
        raise ValueError("local controller cannot claim independent reproduction")
    if dossier.get("human_approval") != "NOT_REQUESTED_OR_GRANTED":
        raise ValueError("local controller cannot claim human approval")
    rows = dossier.get("gates")
    if not isinstance(rows, list):
        raise ValueError("dossier gates must be an array")
    by_id = {row.get("gate_id"): row for row in rows if isinstance(row, dict)}
    if len(by_id) != len(rows):
        raise ValueError("dossier contains malformed or duplicate gate IDs")
    missing = REQUIRED_GATES - by_id.keys()
    extra = by_id.keys() - REQUIRED_GATES
    if missing or extra:
        raise ValueError(f"gate coverage mismatch; missing={sorted(missing)}, extra={sorted(extra)}")
    allowed = {"PASS", "FAIL", "TIMEOUT", "SKIPPED_DEPENDENCY"}
    source_gate_status = by_id["source_head_stability"].get("status")
    if head_unchanged and source_gate_status != "PASS":
        raise ValueError("stable source requires a passing source_head_stability gate")
    if not head_unchanged and source_gate_status == "PASS":
        raise ValueError("unstable source cannot have a passing source_head_stability gate")
    for gate_id, row in by_id.items():
        dependencies = row.get("dependencies", [])
        if not isinstance(dependencies, list) or not all(isinstance(dep, str) for dep in dependencies):
            raise ValueError(f"{gate_id}: dependencies must be an array of gate IDs")
        if any(dep not in by_id for dep in dependencies):
            raise ValueError(f"{gate_id}: dependency references an unknown gate")
        if dependencies != REQUIRED_DEPENDENCIES[gate_id]:
            raise ValueError(f"{gate_id}: dependency edges differ from the required assurance DAG")
        status = row.get("status")
        if status not in allowed:
            raise ValueError(f"{gate_id}: unknown gate status {status!r}")
        if status == "PASS" and row.get("exit_code") != 0:
            raise ValueError(f"{gate_id}: PASS requires exit code zero")
        if status == "FAIL" and row.get("exit_code") in (None, 0):
            raise ValueError(f"{gate_id}: FAIL requires a non-zero exit code")
        if status in {"TIMEOUT", "SKIPPED_DEPENDENCY"} and not row.get("reason"):
            raise ValueError(f"{gate_id}: non-terminal gate state requires a reason")
        for digest_key, artifact_key in (("stdout_sha256", "stdout_artifact"), ("stderr_sha256", "stderr_artifact")):
            artifact = row.get(artifact_key)
            if artifact:
                path = Path(artifact)
                resolved = path.resolve()
                try:
                    resolved.relative_to(artifact_root)
                except ValueError:
                    raise ValueError(f"{gate_id}: {artifact_key} escapes the dossier artifact directory")
                if not resolved.is_file():
                    raise ValueError(f"{gate_id}: referenced {artifact_key} is missing")
                actual = hashlib.sha256(resolved.read_bytes()).hexdigest()
                if actual != row.get(digest_key):
                    raise ValueError(f"{gate_id}: {artifact_key} digest mismatch")
    visiting: set[str] = set()
    visited: set[str] = set()
    def visit(gate_id: str) -> None:
        if gate_id in visiting:
            raise ValueError("gate dependency graph contains a cycle")
        if gate_id in visited:
            return
        visiting.add(gate_id)
        for dependency in by_id[gate_id].get("dependencies", []):
            visit(dependency)
        visiting.remove(gate_id)
        visited.add(gate_id)
    for gate_id in by_id:
        visit(gate_id)
    for gate_id, row in by_id.items():
        dependency_states = [by_id[dep].get("status") for dep in row.get("dependencies", [])]
        if row.get("status") == "PASS" and any(state != "PASS" for state in dependency_states):
            raise ValueError(f"{gate_id}: cannot PASS while a prerequisite is not PASS")
        if row.get("status") == "SKIPPED_DEPENDENCY" and all(state == "PASS" for state in dependency_states):
            raise ValueError(f"{gate_id}: cannot be skipped when all prerequisites passed")
    all_pass = all(row.get("status") == "PASS" for row in rows)
    expected = "REVALIDATE" if all_pass else "BLOCK"
    if dossier.get("disposition") != expected:
        raise ValueError(f"TECT-X disposition must be {expected}, not {dossier.get('disposition')!r}")
    if dossier.get("disposition") == "ACCEPT":
        raise ValueError("local preflight is never sufficient for acceptance")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="execute the bounded E14/E15 gate sequence")
    parser.add_argument("--artifact-dir", type=Path, default=Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "e14-agentic-assurance")
    parser.add_argument("--receipt", type=Path, help="write JSON dossier to this path; stdout if omitted")
    parser.add_argument("--expected-head", required=True, help="required exact source commit SHA to bind this run to")
    args = parser.parse_args()
    if not args.run:
        parser.error("explicit --run is required; this controller never executes on import")
    try:
        dossier = execute(args.artifact_dir, args.expected_head)
        validate_dossier(dossier)
    except Exception as exc:
        blocked = {
            "schema": "imia.e14.agentic_assurance_dossier.v1",
            "disposition": "BLOCK",
            "error": str(exc),
            "expected_head_sha": args.expected_head,
            "independent_reproduction": "NOT_PERFORMED_BY_THIS_RUNNER",
            "human_approval": "NOT_REQUESTED_OR_GRANTED",
            "mathematical_validity": "NOT_ASSESSED",
        }
        if args.receipt:
            args.receipt.parent.mkdir(parents=True, exist_ok=True)
            args.receipt.write_text(json.dumps(blocked, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(blocked, sort_keys=True, indent=2), file=sys.stderr)
        return 2
    payload = json.dumps(dossier, sort_keys=True, indent=2) + "\n"
    if args.receipt:
        args.receipt.parent.mkdir(parents=True, exist_ok=True)
        args.receipt.write_text(payload, encoding="utf-8")
    else:
        sys.stdout.write(payload)
    return 0 if dossier["disposition"] != "BLOCK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
