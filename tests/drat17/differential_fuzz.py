#!/usr/bin/env python3
"""Seeded, reproducible three-way differential fuzzing for the bounded text-DRAT profile."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import random
import subprocess
import tempfile
from datetime import datetime, timezone

REFERENCE_COMMIT = "2e3b2dc0ecf938addbd779d42877b6ed69d9a985"
UNSAT = b"p cnf 1 2\n1 0\n-1 0\n"
SAT = b"p cnf 1 1\n1 0\n"
NON_RUP = b"p cnf 2 1\n-1 2 0\n"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def invoke(command: list[str], cnf: pathlib.Path, proof: pathlib.Path,
           reference: bool = False) -> dict:
    argv = command + [str(cnf), str(proof)] + (["-f"] if reference else [])
    try:
        result = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, check=False, timeout=10)
    except subprocess.TimeoutExpired:
        return {"verdict": "inconclusive", "exit_code": None, "error": "timeout"}
    output = result.stdout + "\n" + result.stderr
    if reference:
        if "s VERIFIED" in output:
            verdict = "accepted"
        elif "s NOT VERIFIED" in output or result.returncode != 0:
            verdict = "rejected"
        else:
            verdict = "inconclusive"
    else:
        verdict = "accepted" if result.returncode == 0 else "rejected"
    return {"verdict": verdict, "exit_code": result.returncode,
            "stdout_tail": result.stdout[-1000:], "stderr_tail": result.stderr[-1000:]}


def make_case(rng: random.Random, family: str, index: int) -> tuple[bytes, bytes, dict[str, str]]:
    prefix = rng.choice([b"", b" ", b"\t", b"\n", b" c fuzz comment\n"])
    eol = rng.choice([b"\n", b"\r\n"])
    spaces = rng.choice([b"", b" ", b"  ", b"\t"])
    if family == "valid-empty":
        return UNSAT, prefix + spaces + b"0" + spaces + eol, {key: "accepted" for key in ("rust", "cpp17", "drat_trim")}
    if family == "valid-trailing-record":
        trailing = rng.choice([b"1 0", b"-1 0", b"c ignored tail", b"1 0 -1 0"])
        expected = {key: "accepted" for key in ("rust", "cpp17", "drat_trim")}
        if not trailing.startswith(b"c"):
            expected["rust"] = "rejected"
        return UNSAT, b"0" + eol + trailing + eol, expected
    if family == "reject-incomplete":
        return SAT, prefix + b"1" + spaces + b"0" + eol, {key: "rejected" for key in ("rust", "cpp17", "drat_trim")}
    if family == "reject-non-rup":
        return NON_RUP, prefix + b"1" + spaces + b"0" + eol + b"0" + eol, {key: "rejected" for key in ("rust", "cpp17", "drat_trim")}
    if family == "reject-out-of-range":
        return SAT, prefix + b"2 0" + eol + b"0" + eol, {key: "rejected" for key in ("rust", "cpp17", "drat_trim")}
    if family == "reject-malformed":
        return SAT, prefix + rng.choice([b"x 0", b"1 nope 0", b"1", b"d"]) + eol, {key: "rejected" for key in ("rust", "cpp17", "drat_trim")}
    raise ValueError(f"unknown fuzz family: {family}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", required=True, type=pathlib.Path)
    parser.add_argument("--reference-repo", required=True, type=pathlib.Path)
    parser.add_argument("--cpp", required=True, type=pathlib.Path)
    parser.add_argument("--rust", required=True, type=pathlib.Path)
    parser.add_argument("--seed", type=int, default=20261228)
    parser.add_argument("--cases-per-family", type=int, default=32)
    parser.add_argument("--evidence", required=True, type=pathlib.Path)
    args = parser.parse_args()

    reference, reference_repo = args.reference.resolve(), args.reference_repo.resolve()
    cpp, rust = args.cpp.resolve(), args.rust.resolve()
    for binary in (reference, cpp, rust):
        if not binary.is_file():
            raise SystemExit(f"required checker not found: {binary}")
    checkout = subprocess.run(["git", "-C", str(reference_repo), "rev-parse", "HEAD"],
                              check=True, capture_output=True, text=True).stdout.strip()
    if checkout != REFERENCE_COMMIT:
        raise SystemExit(f"pinned DRAT-trim mismatch: {checkout}")

    rng = random.Random(args.seed)
    families = ("valid-empty", "valid-trailing-record", "reject-incomplete",
                "reject-non-rup", "reject-out-of-range", "reject-malformed")
    cases = []
    failures = []
    with tempfile.TemporaryDirectory(prefix="imia-e22-fuzz-") as tmp:
        root = pathlib.Path(tmp)
        for family in families:
            for index in range(args.cases_per_family):
                cnf_bytes, proof_bytes, expected = make_case(rng, family, index)
                name = f"{family}-{index:04d}"
                cnf, proof = root / f"{name}.cnf", root / f"{name}.drat"
                cnf.write_bytes(cnf_bytes)
                proof.write_bytes(proof_bytes)
                results = {
                    "rust": invoke([str(rust), "verify-drat"], cnf, proof),
                    "cpp17": invoke([str(cpp)], cnf, proof),
                    "drat_trim": invoke([str(reference)], cnf, proof, reference=True),
                }
                verdicts = {key: value["verdict"] for key, value in results.items()}
                agreement = len(set(verdicts.values())) == 1
                expected_match = all(verdicts[key] == expected[key] for key in expected)
                shared_expectation = len(set(expected.values())) == 1
                case = {
                    "name": name, "family": family, "seed": args.seed,
                    "index": index,
                    "expected_verdict": next(iter(expected.values())) if shared_expectation else None,
                    "expected_verdicts_by_checker": expected,
                    "comparison_classification": (
                        "shared_profile_expectation" if shared_expectation
                        else "documented_profile_divergence"
                    ),
                    "cnf_sha256": sha256(cnf_bytes), "proof_sha256": sha256(proof_bytes),
                    "verdicts": verdicts, "three_way_agreement": agreement,
                    "expected_verdict_match": expected_match, "results": results,
                }
                cases.append(case)
                if not expected_match:
                    failures.append({"case": name, "expected_by_checker": expected, "verdicts": verdicts})
    evidence = {
        "schema": "imia-e22-seeded-drat-differential-fuzz-v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": args.seed, "cases_per_family": args.cases_per_family,
        "families": list(families), "case_count": len(cases),
        "failure_count": len(failures), "failures": failures,
        "reference_commit": checkout,
        "assurance_boundary": (
            "Seeded bounded text-DRAT differential fuzzing over declared grammar and "
            "verdict families. This is not exhaustive fuzzing, unrestricted DRAT "
            "compatibility, proof of checker equivalence, or a P-versus-NP result."
        ),
        "cases": cases,
    }
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(f"E22 differential fuzz: {len(cases)} cases; {len(failures)} disagreements/failures")
    print(f"seed: {args.seed}; reference: {checkout}; evidence: {args.evidence}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
