#!/usr/bin/env python3
"""Metamorphic differential tests for bounded text-DRAT checker invariance."""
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
# Four clauses exclude every assignment to x,y. The two RUP unit additions
# derive y and -y; the final empty clause closes the contradiction.
BASE_CLAUSES = ((1, 2), (-1, 2), (1, -2), (-1, -2))
BASE_PROOF = ((2,), (-2,), ())


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def transform(seed: int) -> tuple[bytes, bytes, dict]:
    rng = random.Random(seed)
    permutation = [1, 2]
    rng.shuffle(permutation)
    signs = {1: rng.choice((-1, 1)), 2: rng.choice((-1, 1))}

    def literal(value: int) -> int:
        mapped = permutation[abs(value) - 1]
        return (1 if value > 0 else -1) * signs[abs(value)] * mapped

    clauses = [tuple(literal(x) for x in clause) for clause in BASE_CLAUSES]
    rng.shuffle(clauses)
    clauses = [tuple(rng.sample(list(clause), len(clause))) for clause in clauses]
    proof = [tuple(literal(x) for x in clause) for clause in BASE_PROOF]
    eol = rng.choice(("\n", "\r\n"))
    clause_lines = []
    for clause in clauses:
        tokens = [str(x) for x in clause] + ["0"]
        clause_lines.append(rng.choice((" ", "  ", "\t")).join(tokens))
    cnf_text = "p cnf 2 4" + eol + eol.join(clause_lines) + eol
    proof_lines = []
    for clause in proof:
        # DIMACS requires a token boundary before the terminating zero.
        # Vary legal whitespace, but never concatenate a literal with `0`.
        separator = rng.choice((" ", "  "))
        proof_lines.append(separator.join([*(str(x) for x in clause), "0"]))
    proof_text = eol.join(proof_lines) + eol
    metadata = {"seed": seed, "variable_permutation": permutation,
                "sign_flips": signs, "clause_order": [list(c) for c in clauses]}
    return cnf_text.encode(), proof_text.encode(), metadata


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
            "stdout_tail": result.stdout[-800:], "stderr_tail": result.stderr[-800:]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", required=True, type=pathlib.Path)
    parser.add_argument("--reference-repo", required=True, type=pathlib.Path)
    parser.add_argument("--cpp", required=True, type=pathlib.Path)
    parser.add_argument("--rust", required=True, type=pathlib.Path)
    parser.add_argument("--seed", type=int, default=20261229)
    parser.add_argument("--cases", type=int, default=128)
    parser.add_argument("--evidence", required=True, type=pathlib.Path)
    args = parser.parse_args()
    if args.cases < 1 or args.cases > 4096:
        raise SystemExit("--cases must be in [1, 4096]")
    reference, reference_repo = args.reference.resolve(), args.reference_repo.resolve()
    cpp, rust = args.cpp.resolve(), args.rust.resolve()
    for binary in (reference, cpp, rust):
        if not binary.is_file():
            raise SystemExit(f"required checker not found: {binary}")
    checkout = subprocess.run(["git", "-C", str(reference_repo), "rev-parse", "HEAD"],
                              check=True, capture_output=True, text=True).stdout.strip()
    if checkout != REFERENCE_COMMIT:
        raise SystemExit(f"pinned DRAT-trim mismatch: {checkout}")

    cases, failures = [], []
    with tempfile.TemporaryDirectory(prefix="imia-e23-metamorphic-") as tmp:
        root = pathlib.Path(tmp)
        for index in range(args.cases):
            cnf_bytes, proof_bytes, transform_meta = transform(args.seed + index)
            cnf, proof = root / f"case-{index:04d}.cnf", root / f"case-{index:04d}.drat"
            cnf.write_bytes(cnf_bytes)
            proof.write_bytes(proof_bytes)
            results = {
                "rust": invoke([str(rust), "verify-drat"], cnf, proof),
                "cpp17": invoke([str(cpp)], cnf, proof),
                "drat_trim": invoke([str(reference)], cnf, proof, reference=True),
            }
            verdicts = {key: value["verdict"] for key, value in results.items()}
            passed = all(v == "accepted" for v in verdicts.values())
            case = {"name": f"metamorphic-{index:04d}", **transform_meta,
                    "expected_verdict": "accepted",
                    "cnf_sha256": sha256(cnf_bytes),
                    "proof_sha256": sha256(proof_bytes),
                    "verdicts": verdicts, "passed": passed, "results": results}
            cases.append(case)
            if not passed:
                failures.append({"case": case["name"], "verdicts": verdicts})
    # Preserve a minimized, explicit parser-compatibility counterexample.
    # A tab between a unit literal and its terminator is accepted by IMIA's
    # checkers but rejected by the pinned DRAT-trim text parser. Keep it out of
    # the shared-profile pass corpus; record it as a known divergence instead.
    tab_cnf_bytes, tab_proof_bytes, tab_meta = transform(args.seed)
    tab_lines = tab_proof_bytes.decode("ascii").splitlines()
    tab_lines[0] = "\\t".join(tab_lines[0].split())
    tab_proof_bytes = ("\\n".join(tab_lines) + "\\n").encode("ascii")
    with tempfile.TemporaryDirectory(prefix="imia-e23-tab-divergence-") as tmp:
        root = pathlib.Path(tmp)
        tab_cnf, tab_proof = root / "tab.cnf", root / "tab.drat"
        tab_cnf.write_bytes(tab_cnf_bytes)
        tab_proof.write_bytes(tab_proof_bytes)
        tab_results = {
            "rust": invoke([str(rust), "verify-drat"], tab_cnf, tab_proof),
            "cpp17": invoke([str(cpp)], tab_cnf, tab_proof),
            "drat_trim": invoke([str(reference)], tab_cnf, tab_proof, reference=True),
        }
    tab_verdicts = {key: value["verdict"] for key, value in tab_results.items()}
    known_divergence = {
        "id": "E23-DIV-01", "classification": "KNOWN_REFERENCE_PROFILE_LIMITATION",
        "trigger": "TAB used as the separator in a DRAT proof record",
        "seed": args.seed, "transformation": tab_meta,
        "cnf_sha256": sha256(tab_cnf_bytes),
        "proof_sha256": sha256(tab_proof_bytes),
        "expected_verdicts": {"rust": "accepted", "cpp17": "accepted", "drat_trim": "rejected"},
        "verdicts": tab_verdicts, "results": tab_results,
        "disposition": "QUARANTINED_FROM_SHARED_PROFILE; retained as a documented compatibility counterexample",
        "recovery": "Do not normalize or discard the disagreement; revisit if the reference parser/profile changes.",
    }
    known_divergence["passed"] = tab_verdicts == known_divergence["expected_verdicts"]

    evidence = {
        "schema": "imia-e23-drat-metamorphic-invariance-v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": args.seed, "case_count": len(cases), "failure_count": len(failures),
        "reference_commit": checkout,
        "base_formula_sha256": sha256(("p cnf 2 4\n1 2 0\n-1 2 0\n1 -2 0\n-1 -2 0\n").encode()),
        "base_proof_sha256": sha256(b"2 0\n-2 0\n0\n"),
        "failures": failures, "cases": cases,\n        "known_profile_divergences": [known_divergence],
        "assurance_boundary": (
            "Finite metamorphic testing under variable bijections/sign flips, clause "
            "permutations, literal permutations, and whitespace/line-ending changes. "
            "Not exhaustive, formal proof, unrestricted DRAT compatibility, or a "
            "P-versus-NP result."
        ),
    }
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(f"E23 metamorphic differential: {len(cases)} cases; {len(failures)} failures")
    return 1 if failures or not known_divergence["passed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
