"""Regression coverage for opt-in TIC benchmark and profiling CLIs."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run_report(script: str, output: Path, *extra_args: str) -> dict:
    env = os.environ.copy()
    env.pop("GITHUB_SHA", None)
    command = [
        sys.executable,
        str(ROOT / "benchmarks" / script),
        "--sizes", "4",
        "--dimensions", "2",
    ]
    if script == "benchmark_tic.py":
        command.extend(["--metrics", "euclidean", "manhattan", "--threshold-fractions", "0.5", "1.0"])
    if script == "benchmark_tic.py":
        command.extend(["--repeats", "1"])
    command.extend(["--output", str(output), *extra_args])
    subprocess.run(
        command,
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    return json.loads(output.read_text(encoding="utf-8"))

def test_benchmark_cli_writes_combined_pipeline_report(tmp_path):
    report = _run_report("benchmark_tic.py", tmp_path / "benchmark.json")
    assert report["benchmark"] == "imia_tic_reference_backend_v1"
    case = report["cases"][0]
    assert case["case_seed"] == report["methodology"]["seed"] + case["point_count"] * 101 + case["coordinate_dimension"]
    assert case["simplex_count"] > 0
    assert case["metric"] in {"euclidean", "manhattan"}
    assert 0 < case["threshold_fraction_of_unit_cube_diameter"] <= 1
    assert len(report["cases"]) == 4
    assert case["combined_pipeline"]["runtime_seconds"]["median"] >= 0
    samples = case["combined_pipeline"]["samples"]
    assert len(samples) == case["combined_pipeline"]["repeats"] == 1
    assert samples[0]["runtime_seconds"] > 0
    assert samples[0]["tracemalloc_peak_bytes"] >= 0

    
def test_benchmark_cli_records_explicit_source_revision(tmp_path):
    report = _run_report(
        "benchmark_tic.py", tmp_path / "revision.json",
        "--source-revision", "abc123def456",
    )
    assert report["source_revision"] == "abc123def456"


def test_profile_cli_writes_stage_profiles(tmp_path):
    report = _run_report("profile_tic.py", tmp_path / "profile.json")
    assert report["profile"] == "imia_tic_reference_backend_cprofile_v1"
    case = report["cases"][0]
    for stage in ("filtration_build", "persistence_reduction", "combined_pipeline"):
        assert case[stage]["total_calls"] > 0
        assert case[stage]["top_functions_by_cumulative_time"]
    assert report["methodology"]["timings_are_benchmark_grade"] is False

def test_scheduled_benchmark_workflow_preserves_baseline_contract():
    workflow = (ROOT / ".github" / "workflows" / "tic-benchmarks.yml").read_text(encoding="utf-8")
    assert 'cron: "17 3 * * 1"' in workflow
    assert "--repeats ${{ inputs.repeats || 7 }}" in workflow
    assert "os: [ubuntu-latest, windows-latest]" in workflow
    assert "--metrics euclidean manhattan" in workflow
    assert "--threshold-fractions 0.5 1.0" in workflow
    assert '--source-revision "${{ github.sha }}"' in workflow
    assert "retention-days: 90" in workflow


def test_profile_cli_records_source_revision_and_case_seed(tmp_path):
    report = _run_report(
        "profile_tic.py", tmp_path / "profile-revision.json",
        "--source-revision", "profileabc123",
    )
    assert report["source_revision"] == "profileabc123"
    case = report["cases"][0]
    assert case["case_seed"] == report["methodology"]["seed"] + case["point_count"] * 101 + case["coordinate_dimension"]
