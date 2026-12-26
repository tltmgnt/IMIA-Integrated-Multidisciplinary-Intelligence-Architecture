"""Cross-language conformance tests against the independent Rust reference."""
import json
import math
import os
import subprocess
from pathlib import Path

import pytest

from imia.pea_omega import calibration_metrics, fleiss_kappa

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "pea_omega_differential.json"


@pytest.fixture(scope="module")
def differential_results():
    request = json.loads(FIXTURE.read_text(encoding="utf-8"))
    completed = subprocess.run(
        [
            "cargo", "run", "--quiet",
            "--manifest-path", str(ROOT / "rust" / "pea_omega" / "Cargo.toml"),
            "--bin", "reference_cli",
        ],
        input=json.dumps(request), text=True, capture_output=True,
        cwd=ROOT, check=True,
    )
    return request, json.loads(completed.stdout)


def assert_close(left, right, *, tolerance=1e-12):
    assert math.isclose(left, right, rel_tol=tolerance, abs_tol=tolerance)


def test_python_and_rust_calibration_estimators_match(differential_results):
    request, rust = differential_results
    rust_by_name = {item["name"]: item for item in rust["calibration"]}
    for scenario in request["calibration_scenarios"]:
        python = calibration_metrics(scenario["cases"], bins=scenario["bins"])
        reference = rust_by_name[scenario["name"]]
        assert python["sample_count"] == reference["sample_count"]
        assert_close(python["brier_score"], reference["brier_score"])
        assert_close(
            python["expected_calibration_error"],
            reference["expected_calibration_error"],
        )
        assert len(python["bins"]) == len(reference["bins"])
        for py_bin, rs_bin in zip(python["bins"], reference["bins"]):
            assert py_bin["bin"] == rs_bin["bin"]
            assert py_bin["count"] == rs_bin["count"]
            for field in ("mean_probability", "observed_rate"):
                assert_close(py_bin[field], rs_bin[field])
            for py_bound, rs_bound in zip(
                py_bin["observed_rate_wilson_95"],
                rs_bin["observed_rate_wilson_95"],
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
