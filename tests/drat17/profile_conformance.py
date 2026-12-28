#!/usr/bin/env python3
"""Deterministic grammar/profile conformance corpus against pinned DRAT-trim."""
import argparse
import hashlib
import json
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
REFERENCE_COMMIT = "2e3b2dc0ecf938addbd779d42877b6ed69d9a985"
CPP_DEFAULT = ROOT / "build" / "drat17-checker"
CARGO = ["cargo", "run", "--quiet", "--manifest-path",
         str(ROOT / "rust" / "imia-cnf" / "Cargo.toml"), "--", "verify-drat"]

def sha256(data):
    return hashlib.sha256(data).hexdigest()

def run(command, cnf, proof):
    return subprocess.run(command + [str(cnf), str(proof)], cwd=ROOT,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, check=False)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", required=True, type=pathlib.Path)
    parser.add_argument("--cpp", type=pathlib.Path, default=CPP_DEFAULT)
    parser.add_argument("--evidence", type=pathlib.Path,
                        default=ROOT / "build" / "drat-profile-conformance.json")
    args = parser.parse_args()
    reference, cpp = args.reference.resolve(), args.cpp.resolve()
    for binary in (reference, cpp):
        if not binary.is_file():
            raise SystemExit(f"required checker not found: {binary}")

    # Cases stay inside the declared bounded text-DRAT profile. They vary
    # whitespace, physical record layout, comments, and deletion behavior.
    base_cnf = b"p cnf 1 2\n1 0\n-1 0\n"
    cases = [
        ("single-line-empty", base_cnf, b"0\n", True),
        ("leading-and-trailing-whitespace", base_cnf, b"  0   \t\r\n", True),
        ("comment-and-blank-lines", base_cnf, b"\n c generated fixture\r\n\n0\r\n", True),
        ("multiline-rup-record", base_cnf, b"1\n0\n0\n", True),
        ("multiple-records-one-line", base_cnf, b"1 0 0\n", True),
        ("crlf-records", base_cnf, b"1 0\r\n0\r\n", True),
        ("valid-trailing-record-after-empty", base_cnf, b"0\n1 0\n", True),
        ("malformed-trailing-data-after-empty", base_cnf, b"0\nnot-a-literal\n", True),
        ("present-clause-deletion", b"p cnf 2 3\n1 0\n-1 0\n2 0\n",
         b"d 2 0\n0\n", True),
        ("absent-clause-deletion", b"p cnf 2 2\n1 0\n-1 0\n",
         b"d 2 0\n0\n", True),
        ("reject-satisfiable-empty", b"p cnf 1 1\n1 0\n", b"0\n", False),
        ("reject-nonredundant-addition", b"p cnf 2 1\n-1 2 0\n",
         b"1 0\n0\n", False),
        ("reject-truncated-proof", base_cnf, b"1 0\n", False),
    ]

    evidence = {
        "schema": "imia-drat-profile-conformance-v1",
        "reference": "https://github.com/marijnheule/drat-trim",
        "reference_commit": REFERENCE_COMMIT,
        "reference_binary_sha256": sha256(reference.read_bytes()),
        "cpp_checker_sha256": sha256(cpp.read_bytes()),
        "cases": [],
    }
    with tempfile.TemporaryDirectory(prefix="imia-drat-profile-") as tmp:
        directory = pathlib.Path(tmp)
        for name, cnf_bytes, proof_bytes, expected in cases:
            cnf = directory / f"{name}.cnf"
            proof = directory / f"{name}.drat"
            cnf.write_bytes(cnf_bytes)
            proof.write_bytes(proof_bytes)
            ref = subprocess.run(
                [str(reference), str(cnf), str(proof), "-I", "-u", "-w"],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, check=False)
            cpp_result = run([str(cpp)], cnf, proof)
            rust_result = run(CARGO, cnf, proof)
            verdicts = {
                "drat_trim": ref.returncode == 0,
                "cpp17": cpp_result.returncode == 0,
                "rust": rust_result.returncode == 0,
            }
            evidence["cases"].append({
                "name": name,
                "formula_sha256": sha256(cnf_bytes),
                "proof_sha256": sha256(proof_bytes),
                "expected_accept": expected,
                "verdicts": verdicts,
            })
            if any(verdict != expected for verdict in verdicts.values()):
                raise SystemExit(
                    f"{name}: expected={expected}, verdicts={verdicts}\n"
                    f"DRAT-trim rc={ref.returncode}: {ref.stdout!r} {ref.stderr!r}\n"
                    f"C++17 rc={cpp_result.returncode}: "
                    f"{cpp_result.stdout!r} {cpp_result.stderr!r}\n"
                    f"Rust rc={rust_result.returncode}: "
                    f"{rust_result.stdout!r} {rust_result.stderr!r}")
            print(f"{name}: all three {'accepted' if expected else 'rejected'}")

    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(json.dumps(evidence, indent=2) + "\n",
                             encoding="utf-8")
    print(f"profile conformance: PASS ({len(cases)} cases)")
    print(f"evidence: {args.evidence}")

if __name__ == "__main__":
    main()
