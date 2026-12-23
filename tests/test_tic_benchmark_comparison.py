"""Tests for TIC benchmark report validation and comparison."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "compare_tic_benchmarks", ROOT / "benchmarks" / "compare_tic_benchmarks.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def _report(runtime=2.0, memory=100, *, platform="Linux", seed=7):
    stages = {
        stage: {
            "runtime_seconds": {"median": runtime, "min": runtime * 0.9, "max": runtime * 1.1},
            "tracemalloc_peak_bytes": {"median": memory, "max": memory + 10},
            "repeats": 3,
            "samples": [
                {"runtime_seconds": runtime * 0.9, "tracemalloc_peak_bytes": max(0, memory - 10)},
                {"runtime_seconds": runtime, "tracemalloc_peak_bytes": memory},
                {"runtime_seconds": runtime * 1.1, "tracemalloc_peak_bytes": memory + 10},
            ],
        }
        for stage in MODULE.STAGES
    }
    return {
        "benchmark": "imia_tic_reference_backend_v1",
        "source_revision": "baseline-revision" if runtime == 2.0 else "candidate-revision",
        "environment": {
            "python": "3.11.8 (main)",
            "implementation": "CPython",
            "platform": platform,
            "processor": "test-cpu",
        },
        "methodology": {
            "seed": seed,
            "warmup_runs_per_operation": 1,
            "repeats": 3,
            "runtime_clock": "time.perf_counter",
            "workload": "deterministic fixture",
            "resource_budgets": {"max_points": 32},
        },
        "cases": [{
            "case_seed": seed + 6 * 101 + 2,
            "point_count": 6,
            "coordinate_dimension": 2,
            "metric": "euclidean",
            "threshold_fraction_of_unit_cube_diameter": 1.0,
            "homology_dimension_cap": 2,
            "edge_threshold": 2 ** 0.5,
            "simplex_count": 41,
            "pairwise_distance_count": 15,
            **stages,
        }],
    }


def test_comparison_reports_ratios_and_environment_differences():
    result = MODULE.compare_reports(
        _report(runtime=2.0, memory=100),
        _report(runtime=1.0, memory=80, platform="Windows"),
    )
    assert result["environment_identical"] is False
    assert result["baseline_source_revision"] == "baseline-revision"
    assert result["candidate_source_revision"] == "candidate-revision"
    assert result["source_revision_metadata_status"] == "available_both"
    row = result["comparisons"][0]["stages"]["combined_pipeline"]
    assert row["runtime_ratio_candidate_over_baseline"] == 0.5
    assert row["memory_ratio_candidate_over_baseline"] == 0.8
    assert "do not establish causation" in result["interpretation"]


def test_comparison_rejects_methodology_and_workload_drift():
    baseline = _report()
    changed_seed = _report(seed=8)
    try:
        MODULE.compare_reports(baseline, changed_seed)
    except ValueError as exc:
        assert "seed" in str(exc)
    else:
        raise AssertionError("methodology drift was accepted")

    changed_workload = _report()
    changed_workload["cases"][0]["metric"] = "manhattan"
    # Keep the report internally valid; metric differences must not be compared as if paired.
    try:
        MODULE.compare_reports(baseline, changed_workload)
    except ValueError as exc:
        assert "case sets differ" in str(exc)
    else:
        raise AssertionError("workload drift was accepted")


def test_report_loader_rejects_non_finite_measurements(tmp_path):
    report = _report()
    report["cases"][0]["filtration_build"]["runtime_seconds"]["median"] = float("nan")
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    try:
        MODULE.load_report(path)
    except ValueError as exc:
        assert "finite and positive" in str(exc)
    else:
        raise AssertionError("non-finite measurement was accepted")


def test_zero_baseline_memory_is_explicitly_undefined():
    result = MODULE.compare_reports(_report(memory=0), _report(memory=10))
    stage = result["comparisons"][0]["stages"]["filtration_build"]
    assert stage["memory_ratio_candidate_over_baseline"] is None
    assert stage["memory_ratio_status"] == "undefined_baseline_zero"



def test_comparison_reports_raw_sample_dispersion():
    result = MODULE.compare_reports(
        _report(runtime=2.0, memory=100),
        _report(runtime=1.0, memory=80),
    )
    stage = result["comparisons"][0]["stages"]["combined_pipeline"]
    assert stage["sample_dispersion_status"] == "available_both"
    assert stage["baseline_sample_count"] == 3
    assert stage["candidate_sample_count"] == 3
    assert stage["baseline_runtime_mad_seconds"] > 0
    assert stage["candidate_memory_mad_bytes"] > 0


def test_comparison_marks_legacy_reports_without_samples():
    baseline = _report()
    candidate = _report()
    for report in (baseline, candidate):
        for stage in MODULE.STAGES:
            report["cases"][0][stage].pop("samples")
            report["cases"][0][stage].pop("repeats")
    result = MODULE.compare_reports(baseline, candidate)
    stage = result["comparisons"][0]["stages"]["filtration_build"]
    assert stage["sample_dispersion_status"] == "unavailable_in_one_or_both_reports"
    assert stage["baseline_runtime_mad_seconds"] is None


def test_report_loader_rejects_inconsistent_raw_sample_count(tmp_path):
    report = _report()
    report["cases"][0]["filtration_build"]["samples"].pop()
    path = tmp_path / "bad-samples.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    try:
        MODULE.load_report(path)
    except ValueError as exc:
        assert "exactly repeats entries" in str(exc)
    else:
        raise AssertionError("inconsistent sample count was accepted")



def test_report_loader_rejects_runtime_summary_drift_from_raw_samples(tmp_path):
    report = _report()
    report["cases"][0]["filtration_build"]["runtime_seconds"]["median"] = 99.0
    path = tmp_path / "drifted-runtime.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    try:
        MODULE.load_report(path)
    except ValueError as exc:
        assert "runtime_seconds.median does not match raw samples" in str(exc)
    else:
        raise AssertionError("runtime summary drift was accepted")


def test_report_loader_rejects_memory_summary_drift_from_raw_samples(tmp_path):
    report = _report()
    report["cases"][0]["filtration_build"]["tracemalloc_peak_bytes"]["max"] = 999
    path = tmp_path / "drifted-memory.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    try:
        MODULE.load_report(path)
    except ValueError as exc:
        assert "tracemalloc_peak_bytes.max does not match raw samples" in str(exc)
    else:
        raise AssertionError("memory summary drift was accepted")


def test_report_loader_rejects_methodology_repeat_mismatch(tmp_path):
    report = _report()
    report["methodology"]["repeats"] = 4
    path = tmp_path / "repeat-mismatch.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    try:
        MODULE.load_report(path)
    except ValueError as exc:
        assert "does not match methodology.repeats" in str(exc)
    else:
        raise AssertionError("methodology repeat mismatch was accepted")



def test_comparator_rejects_case_seed_drift(tmp_path):
    report = _report()
    report["cases"][0]["case_seed"] += 1
    path = tmp_path / "wrong-case-seed.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    try:
        MODULE.load_report(path)
    except ValueError as exc:
        assert "case_seed does not match" in str(exc)
    else:
        raise AssertionError("case seed drift was accepted")


def test_legacy_report_without_case_seed_remains_comparable():
    baseline = _report()
    candidate = _report(runtime=1.0)
    for report in (baseline, candidate):
        report["cases"][0].pop("case_seed")
    result = MODULE.compare_reports(baseline, candidate)
    assert len(result["comparisons"]) == 1
    assert result["comparisons"][0]["workload"]["case_seed"] == 615


def test_comparator_preserves_legacy_missing_source_revision():
    baseline = _report()
    candidate = _report(runtime=1.0)
    baseline.pop("source_revision")
    candidate.pop("source_revision")
    result = MODULE.compare_reports(baseline, candidate)
    assert result["baseline_source_revision"] is None
    assert result["candidate_source_revision"] is None
    assert result["source_revision_metadata_status"] == "unavailable_in_one_or_both_reports"


def test_report_loader_rejects_blank_source_revision(tmp_path):
    report = _report()
    report["source_revision"] = "  "
    path = tmp_path / "blank-revision.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    try:
        MODULE.load_report(path)
    except ValueError as exc:
        assert "source_revision must be a non-empty string" in str(exc)
    else:
        raise AssertionError("blank source revision was accepted")


def test_legacy_comparison_defaults_missing_metric_and_cutoff_metadata():
    baseline = _report()
    candidate = _report(runtime=1.0)
    for report in (baseline, candidate):
        report["cases"][0].pop("metric")
        report["cases"][0].pop("threshold_fraction_of_unit_cube_diameter")
    result = MODULE.compare_reports(baseline, candidate)
    assert result["comparisons"][0]["workload"]["metric"] == "euclidean"
    assert result["comparisons"][0]["workload"]["threshold_fraction_of_unit_cube_diameter"] == 1.0


def test_legacy_v1_methodology_description_remains_comparable():
    baseline = _report()
    candidate = _report(runtime=1.0)
    baseline["methodology"]["workload"] = (
        "deterministic uniform point clouds; full edge threshold; Rips dimension capped at 2"
    )
    candidate["cases"][0].pop("metric")
    candidate["cases"][0].pop("threshold_fraction_of_unit_cube_diameter")
    result = MODULE.compare_reports(baseline, candidate)
    assert len(result["comparisons"]) == 1


def test_report_loader_rejects_cutoff_metadata_inconsistency(tmp_path):
    report = _report()
    report["cases"][0]["threshold_fraction_of_unit_cube_diameter"] = 0.5
    path = tmp_path / "bad-cutoff.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    try:
        MODULE.load_report(path)
    except ValueError as exc:
        assert "edge_threshold does not match" in str(exc)
    else:
        raise AssertionError("inconsistent metric/cutoff metadata was accepted")
