"""Cross-language conformance tests against the independent Rust reference."""
import json
import math
import subprocess
from pathlib import Path

import pytest

from imia.pea_omega import calibration_metrics, fleiss_kappa

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "pea_omega_differential.json"
RUST_MANIFEST = ROOT / "rust" / "pea_omega" / "Cargo.toml"


def run_rust(request):
    return subprocess.run(
        ["cargo", "run", "--quiet", "--manifest-path", str(RUST_MANIFEST),
         "--bin", "reference_cli"],
        input=json.dumps(request), text=True, capture_output=True,
        cwd=ROOT, check=False,
    )


@pytest.fixture(scope="module")
def differential_results():
    request = json.loads(FIXTURE.read_text(encoding="utf-8"))
    completed = run_rust(request)
    assert completed.returncode == 0, completed.stderr
    return request, json.loads(completed.stdout)


def assert_close(left, right, *, tolerance=1e-12):
    assert math.isclose(left, right, rel_tol=tolerance, abs_tol=tolerance)


def test_python_and_rust_calibration_estimators_match(differential_results):
    request, rust = differential_results
    rust_by_name = {item["name"]: item for item in rust["calibration"]}
    assert set(rust_by_name) == {item["name"] for item in request["calibration_scenarios"]}
    for scenario in request["calibration_scenarios"]:
        python = calibration_metrics(scenario["cases"], bins=scenario["bins"])
        reference = rust_by_name[scenario["name"]]
        assert python["sample_count"] == reference["sample_count"]
        assert_close(python["brier_score"], reference["brier_score"])
        assert_close(python["expected_calibration_error"],
                     reference["expected_calibration_error"])
        assert len(python["bins"]) == len(reference["bins"])
        for py_bin, rs_bin in zip(python["bins"], reference["bins"], strict=True):
            assert py_bin["bin"] == rs_bin["bin"]
            assert py_bin["count"] == rs_bin["count"]
            for field in ("mean_probability", "observed_rate"):
                assert_close(py_bin[field], rs_bin[field])
            for py_bound, rs_bound in zip(
                py_bin["observed_rate_wilson_95"],
                rs_bin["observed_rate_wilson_95"], strict=True,
            ):
                assert_close(py_bound, rs_bound)


def test_python_and_rust_fleiss_kappa_match(differential_results):
    request, rust = differential_results
    python = fleiss_kappa(request["ratings"])
    reference = rust["agreement"]
    assert python["item_count"] == reference["item_count"]
    assert python["rater_count"] == reference["rater_count"]
    for field in ("observed_agreement", "expected_agreement", "fleiss_kappa"):
        assert_close(python[field], reference[field])


@pytest.mark.parametrize("case", [
    {"probability": 0.5, "outcome": True},
    {"probability": 0.5, "outcome": 0},
])
def test_python_and_rust_reject_single_case_calibration(case):
    request = {
        "calibration_scenarios": [{"name": "single", "bins": 2, "cases": [case]}],
        "ratings": [["yes", "no"], ["no", "yes"]],
    }
    with pytest.raises(ValueError, match="at least two"):
        calibration_metrics([case], bins=2)
    completed = run_rust(request)
    assert completed.returncode != 0
    assert "TooFewCalibrationCases" in completed.stderr


def test_python_and_rust_accept_integer_binary_outcomes():
    cases = [{"probability": 0.8, "outcome": 1}, {"probability": 0.2, "outcome": 0}]
    python = calibration_metrics(cases, bins=2)
    request = {
        "calibration_scenarios": [{"name": "integer_outcomes", "bins": 2, "cases": cases}],
        "ratings": [["yes", "no"], ["no", "yes"]],
    }
    completed = run_rust(request)
    assert completed.returncode == 0, completed.stderr
    rust = json.loads(completed.stdout)["calibration"][0]
    assert_close(python["brier_score"], rust["brier_score"])
    assert_close(python["expected_calibration_error"],
                 rust["expected_calibration_error"])


def test_python_and_rust_reject_empty_rating_labels():
    ratings = [["yes", " "], ["no", "yes"]]
    with pytest.raises(ValueError, match="nonempty"):
        fleiss_kappa(ratings)
    request = {
        "calibration_scenarios": [{
            "name": "valid", "bins": 2,
            "cases": [{"probability": 0.8, "outcome": True},
                      {"probability": 0.2, "outcome": False}],
        }],
        "ratings": ratings,
    }
    completed = run_rust(request)
    assert completed.returncode != 0
    assert "InvalidRatingLabel" in completed.stderr
