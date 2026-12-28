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
    """Accept exactly one complete DRAT-trim status line; otherwise inconclusive."""
    if isinstance(output, bytes):
        output = output.decode("utf-8", errors="replace")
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
    expected_by_checker = (
        expected if isinstance(expected, dict)
        else {checker: expected for checker in ("drat_trim", "cpp17", "rust")}
    )
    return all(verdicts.get(checker) == expected_by_checker[checker]
               for checker in expected_by_checker)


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


def r25_probe_fixtures():
    """Return deletion-sensitive probes without a trivial contradictory-unit shortcut."""
    duplicate_clause_cnf = (
        b"p cnf 6 8\n1 2 0\n1 2 0\n-1 3 0\n-2 4 0\n"
        b"5 6 0\n5 -6 0\n-5 6 0\n-5 -6 0\n"
    )
    unit_clause_cnf = (
        b"p cnf 4 6\n1 0\n-1 2 0\n"
        b"3 4 0\n3 -4 0\n-3 4 0\n-3 -4 0\n"
    )
    return [
        # The separate 5/6 core is UNSAT without unit propagation. The
        # (2 or 3) addition is RUP only while a copy of (1 or 2) remains.
        ("r25-duplicate-source-delete-once", duplicate_clause_cnf,
         b"d 1 2 0\n2 3 0\n5 0\n-5 0\n0\n"),
        ("r25-duplicate-source-delete-twice", duplicate_clause_cnf,
         b"d 1 2 0\nd 1 2 0\n2 3 0\n5 0\n-5 0\n0\n"),
        ("r25-duplicate-source-delete-three-times", duplicate_clause_cnf,
         b"d 1 2 0\nd 1 2 0\nd 1 2 0\n2 3 0\n5 0\n-5 0\n0\n"),
        # If deletion is ignored, re-adding source unit 1 is redundant. If
        # applied, 1 is not RUP/RAT; the independent 3/4 core avoids shortcut.
        ("r25-unit-source-delete", unit_clause_cnf,
         b"d 1 0\n1 0\n3 0\n-3 0\n0\n"),
    ]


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

    # Every positive reference case must force DRAT-trim to inspect the proof.
    # The earlier contradictory-unit fixtures were UNSAT before proof checking,
    # so "s VERIFIED" did not establish parser or proof-operation behavior.
    # This four-clause 2-variable core is UNSAT but has no unit-propagation
    # contradiction: 1 and -1 are each RUP, followed by the empty clause.
    core_cnf = (
        b"p cnf 2 4\n1 2 0\n1 -2 0\n-1 2 0\n-1 -2 0\n"
    )
    satisfiable_cnf = b"p cnf 1 1\n1 0\n"
    # C=(1 or 2) is duplicated; D=(-1 or 3), E=(-2 or 4).
    # The proof addition (2 or 3) is RUP and RAT while C remains, but neither
    # RUP nor RAT after C is removed. No input unit propagation solves this core.
    duplicate_clause_cnf = (
        b"p cnf 6 8\n1 2 0\n1 2 0\n-1 3 0\n-2 4 0\n"
        b"5 6 0\n5 -6 0\n-5 6 0\n-5 -6 0\n"
    )
    single_clause_cnf = (
        b"p cnf 6 7\n1 2 0\n-1 3 0\n-2 4 0\n"
        b"5 6 0\n5 -6 0\n-5 6 0\n-5 -6 0\n"
    )
    # Unit 1 and (-1 or 2) do not make the input contradictory. If unit
    # deletion is wrongly applied, the following unit-1 addition is neither
    # RUP nor RAT (the latter has the non-AT resolvent 2).
    unit_clause_cnf = (
        b"p cnf 4 6\n1 0\n-1 2 0\n"
        b"3 4 0\n3 -4 0\n-3 4 0\n-3 -4 0\n"
    )
    core_proof = b"1 0\n-1 0\n0\n"
    core_proof_crlf = b"1 0\r\n-1 0\r\n0\r\n"
    cases = [
        ("single-line-empty", core_cnf, b"1 0 -1 0 0\n", True),
        ("leading-and-trailing-whitespace", core_cnf,
         b"  1 0   -1 0 0   \r\n", True),
        ("comment-and-blank-lines", core_cnf,
         b"c generated fixture\r\n\n1 0\r\n-1 0\r\n0\r\n", True),
        ("multiline-rup-record", core_cnf, b"1\n0\n-1\n0\n0\n", True),
        ("multiple-records-one-line", core_cnf, b"1 0 -1 0 0\n", True),
        ("crlf-records", core_cnf, core_proof_crlf, True),
        ("valid-trailing-record-after-empty", core_cnf,
         core_proof + b"3 0\n", True),
        ("malformed-trailing-data-after-empty", core_cnf,
         core_proof + b"not-a-literal\n",
         {"drat_trim": False, "cpp17": True, "rust": True}),
        # The source is UNSAT without unit propagation. Removing one essential
        # source clause makes the terminal empty clause non-RUP; no irrelevant
        # intermediate lemma can be skipped by backward core extraction.
        ("present-clause-deletion", core_cnf,
         b"d 1 2 0\n0\n",
         {"drat_trim": False, "cpp17": False, "rust": False}),
        # Absent deletion is a no-op; the nontrivial refutation remains valid.
        ("absent-clause-deletion",
         b"p cnf 3 4\n1 2 0\n1 -2 0\n-1 2 0\n-1 -2 0\n",
         b"d 3 0\n" + core_proof, True),
        # The unit is essential to the following RUP addition. Acceptance
        # distinguishes ignored unit deletion from actual removal.
        ("unit-clause-deletion-is-ignored", unit_clause_cnf,
         b"d 1 0\n1 0\n3 0\n-3 0\n0\n", True),
        # Exactly one duplicate C is removed; the remaining C makes (2 or 3) RUP.
        ("duplicate-nonunit-deletion-removes-one", duplicate_clause_cnf,
         b"d 1 2 0\n2 3 0\n5 0\n-5 0\n0\n", True),
        ("reject-satisfiable-empty", satisfiable_cnf, b"0\n", False),
        ("reject-nonredundant-addition", b"p cnf 2 1\n-1 2 0\n",
         b"1 0\n0\n", False),
        # A satisfiable source avoids the trivial-UNSAT shortcut; the RUP
        # addition is valid but the trace is incomplete without the empty clause.
        ("reject-truncated-proof", satisfiable_cnf, b"1 0\n",
         {"drat_trim": False, "cpp17": False, "rust": False}),
    ]

    # Nontrivial UNSAT core with duplicated clause A=(1 or 2). One deletion
    # leaves the core UNSAT; deleting both copies makes it SAT. No unit
    # propagation can solve the four-clause core.
    r25_duplicate_cnf = (
        b"p cnf 2 5\n1 2 0\n1 2 0\n1 -2 0\n-1 2 0\n-1 -2 0\n"
    )
    # Unit 1 activates a four-clause 2-variable UNSAT core with no unit
    # propagation. Without the source unit, setting variable 1 false satisfies
    # every clause. This makes unit deletion observable in the following proof.
    r25_unit_cnf = (
        b"p cnf 3 5\n1 0\n-1 2 3 0\n-1 2 -3 0\n"
        b"-1 -2 3 0\n-1 -2 -3 0\n"
    )
    r25_probes = r25_probe_fixtures()

    evidence = {
        "schema": "imia-drat-profile-conformance-v1",
        "reference": "https://github.com/marijnheule/drat-trim",
        "reference_commit": REFERENCE_COMMIT,
        "verified_reference_checkout_head": checkout,
        "reference_binary_sha256": sha256(reference.read_bytes()),
        "cpp_checker_sha256": sha256(cpp.read_bytes()),
        "rust_checker_sha256": sha256(rust.read_bytes()),
        "process_timeout_seconds": PROCESS_TIMEOUT_SECONDS,
        "reference_verdict_policy": (
            "only one exact s VERIFIED or s NOT VERIFIED line is semantic; "
            "missing, repeated, or conflicting markers are inconclusive"
        ),
        "cases": [],
        "r25_deletion_probes": [],
    }
    with tempfile.TemporaryDirectory(prefix="imia-drat-profile-") as tmp:
        directory = pathlib.Path(tmp)
        for name, cnf_bytes, proof_bytes, expected in cases:
            expected_verdicts = (
                expected if isinstance(expected, dict)
                else {checker: expected for checker in ("drat_trim", "cpp17", "rust")}
            )
            expected_accept = (
                expected_verdicts["rust"] if isinstance(expected, dict) else expected
            )
            cnf = directory / f"{name}.cnf"
            proof = directory / f"{name}.drat"
            cnf.write_bytes(cnf_bytes)
            proof.write_bytes(proof_bytes)
            # Default backward checking honors the proof's ordered deletion
            # operations. Forward mode is not the deletion-conformance oracle.
            ref = run([str(reference)], cnf, proof, "pinned DRAT-trim")
            cpp_result = run([str(cpp)], cnf, proof, "C++17 checker")
            rust_result = run([str(rust), "verify-drat"], cnf, proof, "Rust checker")
            reference_output = ref.stdout + ref.stderr
            verdicts = {
                "drat_trim": parse_reference_verdict(reference_output),
                "cpp17": cpp_result.returncode == 0,
                "rust": rust_result.returncode == 0,
            }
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
                    f"{name}: FAIL expected={expected}, verdicts={verdicts}",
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
