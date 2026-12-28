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
