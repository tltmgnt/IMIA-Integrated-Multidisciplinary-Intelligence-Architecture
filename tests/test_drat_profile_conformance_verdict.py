"""Regression tests for explicit DRAT-trim verdict parsing and evidence bytes."""
import base64
import hashlib
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

RUNNER = Path(__file__).parent / "drat17" / "profile_conformance.py"
RUNNER_API = run_path(str(RUNNER))
parse_reference_verdict = RUNNER_API["parse_reference_verdict"]
matches_expected_verdicts = RUNNER_API["matches_expected_verdicts"]
process_evidence = RUNNER_API["process_evidence"]
r25_probe_fixtures = RUNNER_API["r25_probe_fixtures"]


def test_explicit_verified_marker_is_accepted():
    assert parse_reference_verdict("c output\ns VERIFIED\n") is True


def test_explicit_not_verified_marker_is_rejected():
    assert parse_reference_verdict("c output\ns NOT VERIFIED\n") is False


def test_missing_verdict_marker_is_inconclusive_even_after_process_error():
    assert parse_reference_verdict("fatal: checker failed before verdict\n") is None


def test_status_marker_must_be_a_complete_line():
    assert parse_reference_verdict("diagnostic s VERIFIED text\n") is None
    assert parse_reference_verdict("s VERIFIED extra\n") is None


def test_conflicting_status_markers_are_inconclusive():
    assert parse_reference_verdict("s VERIFIED\ns NOT VERIFIED\n") is None


def test_repeated_identical_status_markers_are_inconclusive():
    assert parse_reference_verdict("s VERIFIED\ns VERIFIED\n") is None


def test_surrounding_whitespace_is_accepted_for_single_marker():
    assert parse_reference_verdict("  s NOT VERIFIED  \n") is False


def test_process_evidence_preserves_exact_output_bytes():
    result = SimpleNamespace(
        returncode=2,
        stdout=b"\xff\r\n",
        stderr=b"failure\x00",
    )
    evidence = process_evidence(result)
    assert base64.b64decode(evidence["stdout_base64"]) == result.stdout
    assert base64.b64decode(evidence["stderr_base64"]) == result.stderr
    assert evidence["stdout_sha256"] == hashlib.sha256(result.stdout).hexdigest()
    assert evidence["stderr_sha256"] == hashlib.sha256(result.stderr).hexdigest()
    assert evidence["exit_code"] == 2


def test_explicit_inconclusive_reference_result_is_not_relabelled_as_rejection():
    expected = {"drat_trim": None, "cpp17": False, "rust": False}
    observed = {"drat_trim": None, "cpp17": False, "rust": False}
    assert matches_expected_verdicts(observed, expected)


def test_unexpected_inconclusive_reference_result_still_fails():
    expected = {"drat_trim": False, "cpp17": False, "rust": False}
    observed = {"drat_trim": None, "cpp17": False, "rust": False}
    assert not matches_expected_verdicts(observed, expected)


def test_three_way_expected_verdict_requires_all_checkers_to_match():
    assert matches_expected_verdicts(
        {"drat_trim": True, "cpp17": True, "rust": True}, True)
    assert not matches_expected_verdicts(
        {"drat_trim": True, "cpp17": False, "rust": True}, True)


def test_r25_deletion_probes_avoid_complementary_unit_shortcut():
    fixtures = r25_probe_fixtures()
    assert len(fixtures) == 4
    for name, cnf, proof in fixtures:
        units = set()
        for line in cnf.decode("ascii").splitlines():
            fields = line.split()
            if fields and fields[0] != "p" and fields[-1] == "0":
                literals = fields[:-1]
                if len(literals) == 1:
                    units.add(int(literals[0]))
        assert all(-literal not in units for literal in units), name
        assert proof.startswith(b"d "), name


def test_r25_duplicate_deletion_probes_use_two_copies_and_incremental_deletions():
    fixtures = {name: (cnf, proof) for name, cnf, proof in r25_probe_fixtures()}
    for name, expected_deletions in (
        ("r25-duplicate-source-delete-once", 1),
        ("r25-duplicate-source-delete-twice", 2),
        ("r25-duplicate-source-delete-three-times", 3),
    ):
        cnf, proof = fixtures[name]
        assert cnf.count(b"1 2 0\\n") == 2
        assert proof.count(b"d 1 2 0\\n") == expected_deletions
        assert b"2 3 0\\n" in proof


def test_r25_unit_deletion_probe_has_a_noncontradictory_unit_source():
    fixtures = {name: (cnf, proof) for name, cnf, proof in r25_probe_fixtures()}
    cnf, proof = fixtures["r25-unit-source-delete"]
    assert b"1 0\\n" in cnf
    assert b"-1 0\\n" not in cnf
    assert proof.startswith(b"d 1 0\\n1 0\\n")


def test_r25_duplicate_deletion_probe_has_no_trivial_unit_shortcut():
    probes = {name: (cnf, proof) for name, cnf, proof in r25_probe_fixtures()}
    cnf, once_proof = probes["r25-duplicate-source-delete-once"]
    clauses = [
        line for line in cnf.splitlines()
        if line and not line.startswith(b"p ")
    ]
    assert all(len(line.split()) > 2 for line in clauses)
    assert clauses.count(b"1 2 0") == 2
    assert once_proof == b"d 1 2 0\\n0\\n"


def test_r25_unit_deletion_probe_uses_a_conditional_nontrivial_core():
    probes = {name: (cnf, proof) for name, cnf, proof in r25_probe_fixtures()}
    cnf, proof = probes["r25-unit-source-delete"]
    clauses = [
        line for line in cnf.splitlines()
        if line and not line.startswith(b"p ")
    ]
    assert clauses.count(b"1 0") == 1
    assert all(len(line.split()) > 2 for line in clauses if line != b"1 0")
    assert proof == b"d 1 0\\n1 0\\n2 0\\n-2 0\\n0\\n"
