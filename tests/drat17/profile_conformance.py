#!/usr/bin/env python3
"""Deterministic grammar/profile conformance corpus against pinned DRAT-trim."""
import argparse
import base64
import hashlib
import json
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
REFERENCE_COMMIT = "2e3b2dc0ecf938addbd779d42877b6ed69d9a985"
CPP_DEFAULT = ROOT / "build" / "drat17-checker"
RUST_DEFAULT = ROOT / "rust" / "imia-cnf" / "target" / "release" / "imia-cnf"
PROCESS_TIMEOUT_SECONDS = 20


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def parse_reference_verdict(output):
    """Return one unambiguous, complete DRAT-trim status line; otherwise inconclusive."""
    markers = [
        line.strip()
        for line in output.splitlines()
        if line.strip() in {"s VERIFIED", "s NOT VERIFIED"}
    ]
    if len(markers) != 1:
        return None
    return markers[0] == "s VERIFIED"


def matches_expected_verdicts(verdicts, expected):
    """Compare checker results with declared outcomes, including inconclusive."""
    return all(verdicts.get(checker) == expected[checker] for checker in expected)


def process_evidence(result):
    """Retain exact process bytes plus bounded decoded previews for review."""
    return {
        "exit_code": result.returncode,
        "stdout": result.stdout[-4000:].decode("utf-8", errors="replace"),
        "stderr": result.stderr[-4000:].decode("utf-8", errors="replace"),
        "stdout_sha256": sha256(result.stdout),
        "stderr_sha256": sha256(result.stderr),
        "stdout_base64": base64.b64encode(result.stdout).decode("ascii"),
        "stderr_base64": base64.b64encode(result.stderr).decode("ascii"),
    }


def run(command, cnf, proof, label, suffix=()):
    try:
        return subprocess.run(
            command + [str(cnf), str(proof)] + list(suffix), cwd=ROOT,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            check=False, timeout=PROCESS_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(
            f"{label} timed out after {PROCESS_TIMEOUT_SECONDS}s "
            f"for {cnf.name}") from error


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", required=True, type=pathlib.Path)
    parser.add_argument("--reference-repo", required=True, type=pathlib.Path)
    parser.add_argument("--cpp", type=pathlib.Path, default=CPP_DEFAULT)
    parser.add_argument("--rust", type=pathlib.Path, default=RUST_DEFAULT)
    parser.add_argument("--evidence", type=pathlib.Path,
                        default=ROOT / "build" / "drat-profile-conformance.json")
    args = parser.parse_args()
    reference, reference_repo = args.reference.resolve(), args.reference_repo.resolve()
    cpp, rust = args.cpp.resolve(), args.rust.resolve()
    for binary in (reference, cpp, rust):
        if not binary.is_file():
            raise SystemExit(f"required checker not found: {binary}")

    checkout = subprocess.run(
        ["git", "-C", str(reference_repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True).stdout.strip()
    if checkout != REFERENCE_COMMIT:
        raise SystemExit(
            f"DRAT-trim checkout mismatch: expected {REFERENCE_COMMIT}, got {checkout}")

    # Cases stay inside the declared bounded text-DRAT profile.
    base_cnf = b"p cnf 1 2\n1 0\n-1 0\n"
    satisfiable_cnf = b"p cnf 1 1\n1 0\n"
    # Nontrivial UNSAT core without a unit-propagation shortcut. Deleting
    # any source clause makes the terminal empty-clause addition invalid.
    deletion_core_cnf = (
        b"p cnf 2 4\\n1 2 0\\n1 -2 0\\n-1 2 0\\n-1 -2 0\\n"
    )
    cases = [
        ("single-line-empty", base_cnf, b"0\n", True),
        ("leading-and-trailing-whitespace", base_cnf, b"  0   \t\r\n", True),
        ("comment-and-blank-lines", base_cnf, b"\n c generated fixture\r\n\n0\r\n", True),
        ("multiline-rup-record", base_cnf, b"1\n0\n0\n", True),
        ("multiple-records-one-line", base_cnf, b"1 0 0\n", True),
        ("crlf-records", base_cnf, b"1 0\r\n0\r\n", True),
        ("valid-trailing-record-after-empty", base_cnf, b"0\n1 0\n", True),
        ("malformed-trailing-data-after-empty", base_cnf, b"0\nnot-a-literal\n", True),
        ("present-clause-deletion", deletion_core_cnf,
         b"d 1 2 0\\n0\\n", False),
        ("absent-clause-deletion", b"p cnf 2 2\n1 0\n-1 0\n",
         b"d 2 0\n0\n", True),
        ("reject-satisfiable-empty", satisfiable_cnf, b"0\n", False),
        ("reject-nonredundant-addition", b"p cnf 2 1\n-1 2 0\n",
         b"1 0\n0\n", False),
        # A satisfiable source avoids DRAT-trim's trivial-UNSAT shortcut.
        # The RUP addition is valid, but the trace is incomplete without 0.
        # DRAT-trim emits no unique status marker for this incomplete trace.
        # Preserve its reference outcome as inconclusive, not as rejection.
        ("reject-truncated-proof", satisfiable_cnf, b"1 0\\n",
         {"drat_trim": None, "cpp17": False, "rust": False}),
    ]

    # R25-11 probes intentionally have no expected verdict yet. They preserve
    # the pinned reference's observed behavior before the profile freezes a rule.
    # In particular, DRAT-trim's -f mode may treat unit deletion differently
    # from ordinary clause deletion. Do not turn these observations into a
    # normative contract until the outputs have been reviewed.
    r25_probes = [
        ("r25-duplicate-source-delete-once",
         b"p cnf 3 4\n1 0\n-1 0\n2 3 0\n2 3 0\n",
         b"d 2 3 0\n0\n"),
        ("r25-duplicate-source-delete-twice",
         b"p cnf 3 4\n1 0\n-1 0\n2 3 0\n2 3 0\n",
         b"d 2 3 0\nd 2 3 0\n0\n"),
        ("r25-duplicate-source-delete-three-times",
         b"p cnf 3 4\n1 0\n-1 0\n2 3 0\n2 3 0\n",
         b"d 2 3 0\nd 2 3 0\nd 2 3 0\n0\n"),
        ("r25-unit-source-delete",
         b"p cnf 1 2\n1 0\n-1 0\n",
         b"d 1 0\n0\n"),
    ]

    evidence = {
        "schema": "imia-drat-profile-conformance-v1",
        "reference": "https://github.com/marijnheule/drat-trim",
        "reference_commit": REFERENCE_COMMIT,
        "verified_reference_checkout_head": checkout,
        "reference_binary_sha256": sha256(reference.read_bytes()),
        "cpp_checker_sha256": sha256(cpp.read_bytes()),
        "rust_checker_sha256": sha256(rust.read_bytes()),
        "process_timeout_seconds": PROCESS_TIMEOUT_SECONDS,
        "cases": [],
        "r25_deletion_probes": [],
    }
    with tempfile.TemporaryDirectory(prefix="imia-drat-profile-") as tmp:
        directory = pathlib.Path(tmp)
        for name, cnf_bytes, proof_bytes, expected in cases:
            cnf = directory / f"{name}.cnf"
            proof = directory / f"{name}.drat"
            cnf.write_bytes(cnf_bytes)
            proof.write_bytes(proof_bytes)
            # E18 compares the ordinary backward-checking reference mode.
            # Forward (-f) is isolated to the explicitly labeled R25 probes.
            ref = run([str(reference)], cnf, proof, "pinned DRAT-trim")
            cpp_result = run([str(cpp)], cnf, proof, "C++17 checker")
            rust_result = run([str(rust), "verify-drat"], cnf, proof, "Rust checker")
            reference_output = (
                ref.stdout.decode("utf-8", errors="replace")
                + ref.stderr.decode("utf-8", errors="replace")
            )
            verdicts = {
                "drat_trim": parse_reference_verdict(reference_output),
                "cpp17": cpp_result.returncode == 0,
                "rust": rust_result.returncode == 0,
            }
            expected_verdicts = (
                expected if isinstance(expected, dict)
                else {checker: expected for checker in ("drat_trim", "cpp17", "rust")}
            )
            expected_accept = expected_verdicts["rust"]
            evidence["cases"].append({
                "name": name,
                "formula_sha256": sha256(cnf_bytes),
                "proof_sha256": sha256(proof_bytes),
                "expected_accept": expected_accept,
                "expected_verdicts": expected_verdicts,
                "verdicts": verdicts,
                "checker_results": {
                    "drat_trim": process_evidence(ref),
                    "cpp17": process_evidence(cpp_result),
                    "rust": process_evidence(rust_result),
                },
            })
            if not matches_expected_verdicts(verdicts, expected_verdicts):
                evidence.setdefault("failures", []).append({
                    "case": name,
                    "expected_accept": expected_accept,
                    "expected_verdicts": expected_verdicts,
                    "verdicts": verdicts,
                })
                print(
                    f"{name}: FAIL expected={expected_verdicts}, verdicts={verdicts}",
                    flush=True)
            else:
                print(
                    f"{name}: checker outcomes match {expected_verdicts}",
                    flush=True)


        for name, cnf_bytes, proof_bytes in r25_probes:
            cnf = directory / f"{name}.cnf"
            proof = directory / f"{name}.drat"
            cnf.write_bytes(cnf_bytes)
            proof.write_bytes(proof_bytes)
            ref = run([str(reference)], cnf, proof,
                      "pinned DRAT-trim", ("-f",))
            cpp_result = run([str(cpp)], cnf, proof, "C++17 checker")
            rust_result = run([str(rust), "verify-drat"], cnf, proof, "Rust checker")
            reference_output = (
                ref.stdout.decode("utf-8", errors="replace")
                + ref.stderr.decode("utf-8", errors="replace")
            )
            reference_verdict = parse_reference_verdict(reference_output)
            evidence["r25_deletion_probes"].append({
                "name": name,
                "adjudication_status": "PENDING_REVIEW_NO_EXPECTED_VERDICT",
                "checker_modes": {
                    "drat_trim": ["-f"],
                    "cpp17": ["default"],
                    "rust": ["verify-drat", "default"],
                },
                "comparison_scope": (
                    "observational only: pinned DRAT-trim forward-UNSAT mode is not "
                    "asserted to be mode-equivalent to Rust/C++ default modes"
                ),
                "formula_sha256": sha256(cnf_bytes),
                "proof_sha256": sha256(proof_bytes),
                "observed_verdicts": {
                    "drat_trim_forward_unsat": reference_verdict,
                    "cpp17": cpp_result.returncode == 0,
                    "rust": rust_result.returncode == 0,
                },
                "checker_results": {
                    "drat_trim_forward_unsat": process_evidence(ref),
                    "cpp17": process_evidence(cpp_result),
                    "rust": process_evidence(rust_result),
                },
            })
            print(f"{name}: observed only; profile decision remains pending", flush=True)

    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence["case_count"] = len(evidence["cases"])
    evidence["r25_deletion_probe_count"] = len(evidence["r25_deletion_probes"])
    evidence["failure_count"] = len(evidence.get("failures", []))
    args.evidence.write_text(
        json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(
        f"profile conformance: {'PASS' if not evidence.get('failures') else 'FAIL'} "
        f"({len(cases)} cases; {evidence['failure_count']} failures)",
        flush=True)
    print(f"evidence: {args.evidence}", flush=True)
    if evidence.get("failures"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
