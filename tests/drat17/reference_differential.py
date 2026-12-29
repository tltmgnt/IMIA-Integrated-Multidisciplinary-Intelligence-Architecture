#!/usr/bin/env python3
"""Three-way IMIA DRAT comparison with a pinned, independently built reference."""
from __future__ import annotations
import argparse
import hashlib
import json
import pathlib
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[2]
REFERENCE_COMMIT = "2e3b2dc0ecf938addbd779d42877b6ed69d9a985"
CPP_DEFAULT = ROOT / "build" / "drat17-checker"
RUST_DEFAULT = ROOT / "rust" / "imia-cnf" / "target" / "release" / "imia-cnf"

def sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def invoke(name: str, command: list[str], cnf: pathlib.Path, proof: pathlib.Path,
           reference: bool = False) -> dict[str, Any]:
    argv = command + [str(cnf), str(proof)]
    if reference:
        argv.append("-f")
    started = time.monotonic()
    try:
        completed = subprocess.run(argv, cwd=ROOT, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, check=False, timeout=180)
        output = completed.stdout + "\n" + completed.stderr
        if reference:
            if "s VERIFIED" in output:
                verdict = "accepted"
            elif "s NOT VERIFIED" in output or completed.returncode != 0:
                verdict = "rejected"
            else:
                verdict = "inconclusive"
        else:
            verdict = "accepted" if completed.returncode == 0 else "rejected"
        return {"checker": name, "command": argv, "exit_code": completed.returncode,
            "verdict": verdict, "duration_seconds": round(time.monotonic()-started, 6),
            "stdout_tail": completed.stdout[-4000:], "stderr_tail": completed.stderr[-4000:]}
    except subprocess.TimeoutExpired as error:
        return {"checker": name, "command": argv, "exit_code": None,
            "verdict": "inconclusive", "duration_seconds": round(time.monotonic()-started, 6),
            "stdout_tail": str(error.stdout or "")[-4000:],
            "stderr_tail": str(error.stderr or "")[-4000:],
            "error": "timeout after 180 seconds"}

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", required=True, type=pathlib.Path)
    parser.add_argument("--reference-repo", required=True, type=pathlib.Path)
    parser.add_argument("--reference-examples", required=True, type=pathlib.Path)
    parser.add_argument("--cpp", type=pathlib.Path, default=CPP_DEFAULT)
    parser.add_argument("--rust", type=pathlib.Path, default=RUST_DEFAULT)
    parser.add_argument("--evidence", type=pathlib.Path,
        default=ROOT / "build" / "drat-reference-evidence.json")
    args = parser.parse_args()
    reference, reference_repo = args.reference.resolve(), args.reference_repo.resolve()
    examples, cpp, rust = args.reference_examples.resolve(), args.cpp.resolve(), args.rust.resolve()
    for required in (reference, cpp, rust):
        if not required.is_file():
            raise SystemExit(f"required checker not found: {required}")
    if not examples.is_dir():
        raise SystemExit(f"pinned reference examples not found: {examples}")
    checkout = subprocess.run(["git", "-C", str(reference_repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True).stdout.strip()
    if checkout != REFERENCE_COMMIT:
        raise SystemExit(f"DRAT-trim checkout mismatch: expected {REFERENCE_COMMIT}, got {checkout}")

    cases: list[tuple[str, str, pathlib.Path, pathlib.Path, str]] = []
    for stem in ("example-4-vars", "example-Schur", "uuf-30-1"):
        cnf, proof = examples / f"{stem}.cnf", examples / f"{stem}.drat"
        if not cnf.is_file() or not proof.is_file():
            raise SystemExit(f"pinned DRAT-trim example is incomplete: {stem}")
        cases.append((f"upstream-{stem}", "pinned upstream example", cnf, proof, "accepted"))

    with tempfile.TemporaryDirectory(prefix="imia-drat-reference-") as temporary:
        directory = pathlib.Path(temporary)
        def fixture(name: str, cnf_text: str, proof_text: str, expected: str) -> None:
            cnf, proof = directory / f"{name}.cnf", directory / f"{name}.drat"
            cnf.write_text(cnf_text, encoding="ascii")
            proof.write_text(proof_text, encoding="ascii")
            cases.append((name, "IMIA synthetic fixture", cnf, proof, expected))
        fixture("synthetic-contradictory-units", "p cnf 1 2\n1 0\n-1 0\n", "0\n", "accepted")
        fixture("synthetic-trailing-record-after-empty", "p cnf 1 2\n1 0\n-1 0\n", "0\n1 0\n", {"rust": "rejected", "cpp17": "accepted", "drat_trim": "accepted"})
        fixture("synthetic-invalid-rup-addition", "p cnf 2 1\n-1 2 0\n", "1 0\n0\n", "rejected")
        fixture("synthetic-missing-terminal-empty", "p cnf 1 1\n1 0\n", "1 0\n", "rejected")
        fixture("synthetic-empty-claim-on-satisfiable-source", "p cnf 1 1\n1 0\n", "0\n", "rejected")

        artifact: dict[str, Any] = {
            "schema": "imia-drat-three-way-differential-v3",
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "repository": "tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture",
            "reference": {"repository": "https://github.com/marijnheule/drat-trim",
                "commit": REFERENCE_COMMIT, "verified_checkout_head": checkout,
                "binary_path": str(reference), "binary_sha256": sha256_file(reference),
                "mode": "forward (-f); check each addition in sequence"},
            "checkers": {
                "cpp17": {"binary_path": str(cpp), "binary_sha256": sha256_file(cpp)},
                "rust": {"binary_path": str(rust), "binary_sha256": sha256_file(rust)}},
            "cases": [], "failures": [],
            "assurance_boundary": ("Finite three-way differential evidence, not proof of checker "
                "equivalence or correctness. Binary DRAT, LRAT, solver-specific extensions, and "
                "out-of-range proof-variable policy differences are outside the shared comparison "
                "profile. Independent reproduction and adversarial review remain required.")}
        for name, origin, cnf, proof, expected in cases:
            cnf_bytes, proof_bytes = cnf.read_bytes(), proof.read_bytes()
            results = {
                "rust": invoke("rust", [str(rust), "verify-drat"], cnf, proof),
                "cpp17": invoke("cpp17", [str(cpp)], cnf, proof),
                "drat_trim": invoke("drat_trim", [str(reference)], cnf, proof, reference=True)}
            verdicts = {key: value["verdict"] for key, value in results.items()}
            agreement = len(set(verdicts.values())) == 1
            expected_by_checker = (
                expected if isinstance(expected, dict)
                else {checker: expected for checker in ("drat_trim", "cpp17", "rust")}
            )
            expected_match = all(
                verdicts[checker] == expected_value
                for checker, expected_value in expected_by_checker.items()
            )
            artifact["cases"].append({"name": name, "origin": origin,
                "expected_verdict": expected if not isinstance(expected, dict) else None,
                "expected_verdicts_by_checker": expected_by_checker,
                "comparison_classification": (
                    "documented_profile_divergence"
                    if len(set(expected_by_checker.values())) > 1
                    else "shared_profile_expectation"
                ),
                "source_dimacs_sha256": sha256_bytes(cnf_bytes),
                "proof_sha256": sha256_bytes(proof_bytes), "results": results,
                "three_way_agreement": agreement, "expected_verdict_match": expected_match})
            if not expected_match:
                artifact["failures"].append({"case": name, "expected": expected, "actual": verdicts})
            print(f"{name}: {verdicts}; expected={expected_by_checker}; three_way_agreement={agreement}")
        args.evidence.parent.mkdir(parents=True, exist_ok=True)
        args.evidence.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
        print(f"evidence: {args.evidence}")
        print(f"reference commit: {checkout}")
        print(f"cases: {len(cases)}; failures: {len(artifact['failures'])}")
        return 1 if artifact["failures"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
