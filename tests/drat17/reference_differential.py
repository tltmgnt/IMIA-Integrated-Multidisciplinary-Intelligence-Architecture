#!/usr/bin/env python3
"""Compare IMIA DRAT checkers with one pinned upstream DRAT-trim build."""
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


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def invoke(command, cnf, proof):
    return subprocess.run(command + [str(cnf), str(proof)], cwd=ROOT,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, check=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", required=True, type=pathlib.Path)
    parser.add_argument("--reference-examples", required=True, type=pathlib.Path)
    parser.add_argument("--cpp", type=pathlib.Path, default=CPP_DEFAULT)
    parser.add_argument("--evidence", type=pathlib.Path,
                        default=ROOT / "build" / "drat-reference-evidence.json")
    args = parser.parse_args()

    reference = args.reference.resolve()
    examples = args.reference_examples.resolve()
    cpp = args.cpp.resolve()
    for required in (reference, cpp):
        if not required.is_file():
            raise SystemExit(f"required checker not found: {required}")
    if not examples.is_dir():
        raise SystemExit(f"pinned reference examples not found: {examples}")

    # The three official examples exercise more than a hand-written toy corpus.
    cases = []
    for stem in ("example-4-vars", "example-Schur", "uuf-30-1"):
        cnf = examples / f"{stem}.cnf"
        proof = examples / f"{stem}.drat"
        if not cnf.is_file() or not proof.is_file():
            raise SystemExit(f"pinned DRAT-trim example is incomplete: {stem}")
        cases.append((f"upstream-{stem}", cnf, proof, True))

    with tempfile.TemporaryDirectory(prefix="imia-drat-reference-") as tmp:
        directory = pathlib.Path(tmp)
        cnf = directory / "contradictory-units.cnf"
        cnf.write_text("p cnf 1 2\n1 0\n-1 0\n", encoding="ascii")
        proof = directory / "empty-clause.drat"
        proof.write_text("0\n", encoding="ascii")
        cases.append(("synthetic-rup-empty", cnf, proof, True))

        trailing = directory / "trailing-after-empty.drat"
        trailing.write_text("0\n1 0\n", encoding="ascii")
        cases.append(("trailing-record-after-empty", cnf, trailing, True))

        sat_cnf = directory / "satisfiable.cnf"
        sat_cnf.write_text("p cnf 1 1\n1 0\n", encoding="ascii")
        cases.append(("reject-empty-on-satisfiable", sat_cnf, proof, False))

        invalid_cnf = directory / "nonredundant-addition.cnf"
        invalid_cnf.write_text("p cnf 2 1\n-1 2 0\n", encoding="ascii")
        bad_proof = directory / "nonredundant-addition.drat"
        bad_proof.write_text("1 0\n0\n", encoding="ascii")
        cases.append(("reject-nonredundant-addition", invalid_cnf, bad_proof, False))

        evidence = {
            "schema": "imia-drat-reference-differential-v1",
            "reference": "https://github.com/marijnheule/drat-trim",
            "reference_commit": REFERENCE_COMMIT,
            "reference_binary_sha256": digest(reference),
            "cpp_checker_sha256": digest(cpp),
            "cases": [],
        }
        for name, formula, certificate, expected in cases:
            # DRAT-trim expects positional input/proof paths before command options.
            ref = subprocess.run([str(reference), str(formula), str(certificate), "-I", "-u", "-w"],
                                 cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 text=True, check=False)
            cpp_result = invoke([str(cpp)], formula, certificate)
            rust_result = invoke(CARGO, formula, certificate)
            verdicts = {
                "drat_trim": ref.returncode == 0,
                "cpp17": cpp_result.returncode == 0,
                "rust": rust_result.returncode == 0,
            }
            item = {
                "name": name,
                "expected_accept": expected,
                "formula_sha256": digest(formula),
                "proof_sha256": digest(certificate),
                "verdicts": verdicts,
            }
            evidence["cases"].append(item)
            if any(value != expected for value in verdicts.values()):
                raise SystemExit(
                    f"{name}: reference/implementation disagreement or unexpected verdict "
                    f"(expected={expected}, got={verdicts})\n"
                    f"DRAT-trim: rc={ref.returncode} stdout={ref.stdout!r} stderr={ref.stderr!r}\n"
                    f"C++17: rc={cpp_result.returncode} stdout={cpp_result.stdout!r} stderr={cpp_result.stderr!r}\n"
                    f"Rust: rc={rust_result.returncode} stdout={rust_result.stdout!r} stderr={rust_result.stderr!r}"
                )
            print(f"{name}: all three {'accepted' if expected else 'rejected'}")

        args.evidence.parent.mkdir(parents=True, exist_ok=True)
        args.evidence.write_text(json.dumps(evidence, indent=2) + "\n",
                                 encoding="utf-8")
        print(f"reference differential: PASS ({len(cases)} cases)")
        print(f"reference commit: {REFERENCE_COMMIT}")
        print(f"reference binary SHA-256: {evidence['reference_binary_sha256']}")
        print(f"evidence: {args.evidence}")


if __name__ == "__main__":
    main()
