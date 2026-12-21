"""Run a human-reviewed Lean sublemma and record reproducible check evidence.

This is a local verification adapter, not a sandbox for untrusted Lean source.
Only trusted, human-reviewed source inside the pinned IMIA Lean project may be
submitted. The runner never edits proof registries or promotes claims.
"""
from __future__ import annotations
import argparse, hashlib, json, re, subprocess, tempfile
from pathlib import Path
from typing import Any

SCHEMA = "imia.lean.sublemma-check.v1"
DEFAULT_TIMEOUT_SECONDS = 120
MAX_SOURCE_BYTES = 512_000
_FORBIDDEN = re.compile(r"\\b(?:sorry|admit|axiom)\\b")
_THEOREM_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_'.]*$")

def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def verify_sublemma(source_path: str | Path, theorem_name: str, *,
                    project_dir: str | Path, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
                    approved_specification_id: str, human_reviewed: bool) -> dict[str, Any]:
    """Compile reviewed Lean source; record the named theorem's axiom report."""
    if human_reviewed is not True:
        raise ValueError("Lean execution requires explicit human_reviewed=True")
    if not isinstance(approved_specification_id, str) or not approved_specification_id.strip():
        raise ValueError("approved_specification_id is required")
    if not isinstance(theorem_name, str) or not _THEOREM_NAME.fullmatch(theorem_name):
        raise ValueError("theorem_name must be a qualified Lean identifier")
    if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 600:
        raise ValueError("timeout_seconds must be an integer between 1 and 600")
    project = Path(project_dir).resolve(strict=True)
    source = Path(source_path).resolve(strict=True)
    if not project.is_dir() or not (project / "lakefile.lean").is_file():
        raise ValueError("project_dir must contain lakefile.lean")
    if not source.is_file() or not source.is_relative_to(project):
        raise ValueError("source_path must be a file inside the Lean project")
    raw = source.read_bytes()
    if not raw or len(raw) > MAX_SOURCE_BYTES:
        raise ValueError("Lean source must be nonempty and at most 512000 bytes")
    text = raw.decode("utf-8")
    if _FORBIDDEN.search(text):
        raise ValueError("source contains forbidden proof escape: sorry, admit, or axiom")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".lean",
                                     prefix=".imia-check-", dir=source.parent,
                                     delete=False) as handle:
        check_path = Path(handle.name)
        handle.write(text)
        handle.write(f"\n#print axioms {theorem_name}\n")
    try:
        command = ["lake", "env", "lean", str(check_path.relative_to(project))]
        try:
            completed = subprocess.run(command, cwd=project, capture_output=True,
                                       text=True, timeout=timeout_seconds, check=False)
        except subprocess.TimeoutExpired as exc:
            return {
                "schema": SCHEMA, "status": "TIMEOUT",
                "specification_id": approved_specification_id.strip(),
                "theorem_name": theorem_name,
                "source_path": source.relative_to(project).as_posix(),
                "source_sha256": _sha256(raw), "timeout_seconds": timeout_seconds,
                "stdout": exc.stdout or "", "stderr": exc.stderr or "",
                "human_reviewed": True, "proof_registry_mutated": False,
                "claim_promoted": False, "millennium_problem_solved": False,
            }
        output = (completed.stdout or "") + "\n" + (completed.stderr or "")
        axiom_line = next((line.strip() for line in output.splitlines()
                           if "depends on axioms:" in line), None)
        return {
            "schema": SCHEMA,
            "status": "LEAN_ACCEPTED" if completed.returncode == 0 else "LEAN_REJECTED",
            "specification_id": approved_specification_id.strip(),
            "theorem_name": theorem_name,
            "source_path": source.relative_to(project).as_posix(),
            "source_sha256": _sha256(raw),
            "command": ["lake", "env", "lean", "<project-relative-check-file>"],
            "return_code": completed.returncode,
            "axiom_report_line": axiom_line,
            "stdout": completed.stdout, "stderr": completed.stderr,
            "human_reviewed": True, "proof_registry_mutated": False,
            "claim_promoted": False, "millennium_problem_solved": False,
            "limitations": [
                "LEAN_ACCEPTED means only that Lean accepted the encoded declaration.",
                "The runner does not establish correspondence with an external theorem statement.",
                "The axiom report must be reviewed; imported dependencies may use axioms.",
                "Lean elaboration is not sandboxed: run only trusted, human-reviewed source.",
                "No proof registry write, claim promotion, or global conjecture certification occurs.",
            ],
        }
    finally:
        check_path.unlink(missing_ok=True)

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--project-dir", type=Path, default=Path("formal/lean"))
    parser.add_argument("--theorem", required=True)
    parser.add_argument("--specification-id", required=True)
    parser.add_argument("--human-reviewed", action="store_true")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify_sublemma(args.source, args.theorem, project_dir=args.project_dir,
        timeout_seconds=args.timeout, approved_specification_id=args.specification_id,
        human_reviewed=args.human_reviewed)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered)
    if result["status"] != "LEAN_ACCEPTED":
        raise SystemExit(1)

if __name__ == "__main__":
    main()
