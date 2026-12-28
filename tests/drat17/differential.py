#!/usr/bin/env python3
"""Differential smoke corpus for the independent C++17 and Rust DRAT checkers."""
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
CPP = ROOT / "build" / "drat17-checker"
CARGO = ["cargo", "run", "--quiet", "--manifest-path",
         str(ROOT / "rust" / "imia-cnf" / "Cargo.toml"), "--", "verify-drat"]

CASES = [
    ("unsat-empty-rup", "p cnf 1 2\n1 0\n-1 0\n", "0\n", True),
    ("unsat-with-deletion", "p cnf 2 3\n1 0\n-1 0\n2 0\n", "d 2 0\n0\n", True),
    ("satisfiable-source", "p cnf 1 1\n1 0\n", "0\n", False),
    ("invalid-addition", "p cnf 2 1\n-1 2 0\n", "1 0\n0\n", False),
    ("truncated-proof", "p cnf 1 2\n1 0\n-1 0\n", "1 0\n", False),
    ("out-of-range", "p cnf 1 2\n1 0\n-1 0\n", "2 0\n0\n", False),
    ("multiline-record", "p cnf 1 2\n1 0\n-1 0\n", "d\n1\n0\n0\n", True),
]

def run(command, cnf_path, proof_path):
    return subprocess.run(command + [str(cnf_path), str(proof_path)],
                          cwd=ROOT, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, check=False)

def main():
    subprocess.run([str(CPP), "--self-test"], check=True, cwd=ROOT)
    with tempfile.TemporaryDirectory(prefix="drat-diff-") as tmp:
        directory = pathlib.Path(tmp)
        for name, cnf, proof, expected in CASES:
            cnf_path = directory / f"{name}.cnf"
            proof_path = directory / f"{name}.drat"
            cnf_path.write_text(cnf, encoding="utf-8")
            proof_path.write_text(proof, encoding="utf-8")
            cpp = run([str(CPP)], cnf_path, proof_path)
            rust = run(CARGO, cnf_path, proof_path)
            cpp_ok = cpp.returncode == 0
            rust_ok = rust.returncode == 0
            if cpp_ok != rust_ok:
                raise SystemExit(
                    f"{name}: differential disagreement\n"
                    f"C++ rc={cpp.returncode} stdout={cpp.stdout!r} stderr={cpp.stderr!r}\n"
                    f"Rust rc={rust.returncode} stdout={rust.stdout!r} stderr={rust.stderr!r}"
                )
            if cpp_ok != expected:
                raise SystemExit(f"{name}: both checkers returned {cpp_ok}, expected {expected}")
            print(f"{name}: {'accepted' if cpp_ok else 'rejected'} by both")
    print("differential corpus: passed")

if __name__ == "__main__":
    main()
