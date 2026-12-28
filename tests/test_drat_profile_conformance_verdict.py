"""Regression tests for explicit DRAT-trim verdict parsing."""
from pathlib import Path
from runpy import run_path

RUNNER = Path(__file__).parent / "drat17" / "profile_conformance.py"
parse_reference_verdict = run_path(str(RUNNER))["parse_reference_verdict"]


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


def test_surrounding_whitespace_is_accepted_for_single_marker():
    assert parse_reference_verdict("  s NOT VERIFIED  \n") is False


def test_process_evidence_preserves_exact_output_bytes():
    import base64
    from types import SimpleNamespace

    process_evidence = run_path(str(RUNNER))["process_evidence"]
    result = SimpleNamespace(returncode=2, stdout=b"\\xff\\r\\n", stderr=b"failure\\x00")
    evidence = process_evidence(result)
    assert base64.b64decode(evidence["stdout_base64"]) == result.stdout
    assert base64.b64decode(evidence["stderr_base64"]) == result.stderr
    assert evidence["exit_code"] == 2



def test_repeated_identical_status_markers_are_inconclusive():
    assert parse_reference_verdict("s VERIFIED\ns VERIFIED\n") is None
