"""Validate and compare TIC benchmark JSON reports without hiding workload drift.

Usage:
    python benchmarks/compare_tic_benchmarks.py baseline.json candidate.json --output comparison.json

Ratios are candidate / baseline. Environment differences are reported, not
normalized away; measurements remain descriptive rather than causal claims.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path

STAGES = ("filtration_build", "persistence_reduction", "combined_pipeline")
WORKLOAD_FIELDS = (
    "case_seed",
    "point_count",
    "coordinate_dimension",
    "metric",
    "threshold_fraction_of_unit_cube_diameter",
    "homology_dimension_cap",
    "edge_threshold",
    "simplex_count",
    "pairwise_distance_count",
)


def _case_key(case: dict, methodology: dict) -> tuple:
    """Return a workload key, deriving case seeds for legacy v1 reports."""
    size = case.get("point_count")
    dimension = case.get("coordinate_dimension")
    base_seed = methodology.get("seed")
    if (
        not isinstance(base_seed, int)
        or isinstance(base_seed, bool)
        or not isinstance(size, int)
        or isinstance(size, bool)
        or not isinstance(dimension, int)
        or isinstance(dimension, bool)
    ):
        raise ValueError("benchmark seed, point_count, and coordinate_dimension must be integers")
    expected_seed = base_seed + size * 101 + dimension
    case_seed = case.get("case_seed", expected_seed)
    if not isinstance(case_seed, int) or isinstance(case_seed, bool):
        raise ValueError("case_seed must be an integer")
    if case_seed != expected_seed:
        raise ValueError("case_seed does not match the documented deterministic seed derivation")
    values = []
    for field in WORKLOAD_FIELDS:
        if field == "case_seed": values.append(case_seed)
        elif field == "metric": values.append(case.get(field, "euclidean"))
        elif field == "threshold_fraction_of_unit_cube_diameter":
            values.append(case.get(field, 1.0))
        else: values.append(case[field])
    return tuple(values)


def _finite_number(value, label: str, *, positive: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be numeric")
    number = float(value)
    if not math.isfinite(number) or (number <= 0 if positive else number < 0):
        qualifier = "finite and positive" if positive else "finite and non-negative"
        raise ValueError(f"{label} must be {qualifier}")
    return number


def load_report(path: Path) -> dict:
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read JSON report {path}: {exc}") from exc
    if not isinstance(report, dict) or report.get("benchmark") != "imia_tic_reference_backend_v1":
        raise ValueError(f"{path} is not a supported TIC benchmark report")
    methodology = report.get("methodology")
    environment = report.get("environment")
    cases = report.get("cases")
    if not isinstance(methodology, dict) or not isinstance(environment, dict) or not isinstance(cases, list) or not cases:
        raise ValueError(f"{path} is missing methodology, environment, or non-empty cases")
    source_revision = report.get("source_revision")
    if source_revision is not None and (
        not isinstance(source_revision, str) or not source_revision.strip()
    ):
        raise ValueError(f"{path} source_revision must be a non-empty string when present")
    required_methodology = ("seed", "warmup_runs_per_operation", "runtime_clock", "workload", "resource_budgets")
    if any(key not in methodology for key in required_methodology):
        raise ValueError(f"{path} has incomplete methodology metadata")
    seen = set()
    for index, case in enumerate(cases):
        if not isinstance(case, dict) or any(key not in case for key in WORKLOAD_FIELDS if key not in {"case_seed", "metric", "threshold_fraction_of_unit_cube_diameter"}):
            raise ValueError(f"{path} case {index} has incomplete workload metadata")
        metric = case.get("metric", "euclidean")
        if metric not in {"euclidean", "manhattan"}:
            raise ValueError(f"{path} case {index} has unsupported metric")
        fraction = _finite_number(
            case.get("threshold_fraction_of_unit_cube_diameter", 1.0),
            f"case {index}.threshold_fraction_of_unit_cube_diameter",
            positive=True,
        )
        if fraction > 1:
            raise ValueError(f"{path} case {index} threshold fraction must be at most 1")
        dimension = case["coordinate_dimension"]
        diameter = dimension ** 0.5 if metric == "euclidean" else float(dimension)
        expected_threshold = diameter * fraction
        actual_threshold = _finite_number(case.get("edge_threshold"), f"case {index}.edge_threshold")
        if not math.isclose(actual_threshold, expected_threshold, rel_tol=1e-9, abs_tol=1e-12):
            raise ValueError(f"{path} case {index} edge_threshold does not match metric and cutoff fraction")
        key = _case_key(case, methodology)
        if key in seen:
            raise ValueError(f"{path} contains duplicate workload case {key}")
        seen.add(key)
        for stage in STAGES:
            measurements = case.get(stage)
            if not isinstance(measurements, dict):
                raise ValueError(f"{path} case {index} is missing stage {stage}")
            runtime = measurements.get("runtime_seconds", {})
            memory = measurements.get("tracemalloc_peak_bytes", {})
            _finite_number(runtime.get("median"), f"{stage}.runtime_seconds.median", positive=True)
            _finite_number(memory.get("median"), f"{stage}.tracemalloc_peak_bytes.median")
            samples = measurements.get("samples")
            if samples is not None:
                repeats = measurements.get("repeats")
                if not isinstance(repeats, int) or isinstance(repeats, bool) or repeats < 1:
                    raise ValueError(f"{stage}.repeats must be a positive integer")
                if not isinstance(samples, list) or len(samples) != repeats:
                    raise ValueError(f"{stage}.samples must contain exactly repeats entries")
                runtime_samples = []
                memory_samples = []
                for sample_index, sample in enumerate(samples):
                    if not isinstance(sample, dict):
                        raise ValueError(f"{stage}.samples[{sample_index}] must be an object")
                    runtime_samples.append(_finite_number(
                        sample.get("runtime_seconds"),
                        f"{stage}.samples[{sample_index}].runtime_seconds",
                        positive=True,
                    ))
                    memory_samples.append(_finite_number(
                        sample.get("tracemalloc_peak_bytes"),
                        f"{stage}.samples[{sample_index}].tracemalloc_peak_bytes",
                    ))
                runtime_summary = measurements.get("runtime_seconds", {})
                memory_summary = measurements.get("tracemalloc_peak_bytes", {})
                expected_runtime = {
                    "min": min(runtime_samples),
                    "median": statistics.median(runtime_samples),
                    "max": max(runtime_samples),
                }
                for field, expected in expected_runtime.items():
                    actual = _finite_number(
                        runtime_summary.get(field),
                        f"{stage}.runtime_seconds.{field}",
                        positive=True,
                    )
                    if not math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-12):
                        raise ValueError(
                            f"{stage}.runtime_seconds.{field} does not match raw samples"
                        )
                expected_memory = {
                    "median": int(statistics.median(memory_samples)),
                    "max": max(memory_samples),
                }
                for field, expected in expected_memory.items():
                    actual = _finite_number(
                        memory_summary.get(field),
                        f"{stage}.tracemalloc_peak_bytes.{field}",
                    )
                    if actual != expected:
                        raise ValueError(
                            f"{stage}.tracemalloc_peak_bytes.{field} does not match raw samples"
                        )
                methodology_repeats = methodology.get("repeats")
                if methodology_repeats is not None and methodology_repeats != repeats:
                    raise ValueError(
                        f"{stage}.repeats does not match methodology.repeats"
                    )
    return report


def _environment_signature(environment: dict) -> dict:
    version = str(environment.get("python", "")).split()[0]
    return {
        "python_version": version,
        "implementation": environment.get("implementation"),
        "platform": environment.get("platform"),
        "processor": environment.get("processor"),
    }


def _median_absolute_deviation(values: list[float]) -> float | None:
    """Return the median absolute deviation, or None when raw samples are absent."""
    if not values:
        return None
    center = statistics.median(values)
    return float(statistics.median([abs(value - center) for value in values]))


def compare_reports(baseline: dict, candidate: dict) -> dict:
    if baseline["benchmark"] != candidate["benchmark"]:
        raise ValueError("benchmark formats differ")
    for field in ("seed", "warmup_runs_per_operation", "runtime_clock", "resource_budgets"):
        if baseline["methodology"].get(field) != candidate["methodology"].get(field):
            raise ValueError(f"methodology mismatch for {field}")
    baseline_cases = {_case_key(case, baseline["methodology"]): case for case in baseline["cases"]}
    candidate_cases = {_case_key(case, candidate["methodology"]): case for case in candidate["cases"]}
    if baseline_cases.keys() != candidate_cases.keys():
        missing = sorted(map(str, baseline_cases.keys() - candidate_cases.keys()))
        extra = sorted(map(str, candidate_cases.keys() - baseline_cases.keys()))
        raise ValueError(f"workload case sets differ; missing from candidate={missing}, extra in candidate={extra}")

    base_env = _environment_signature(baseline["environment"])
    candidate_env = _environment_signature(candidate["environment"])
    comparisons = []
    for key in sorted(baseline_cases, key=str):
        left, right = baseline_cases[key], candidate_cases[key]
        stages = {}
        for stage in STAGES:
            base_runtime = float(left[stage]["runtime_seconds"]["median"])
            candidate_runtime = float(right[stage]["runtime_seconds"]["median"])
            base_memory = float(left[stage]["tracemalloc_peak_bytes"]["median"])
            candidate_memory = float(right[stage]["tracemalloc_peak_bytes"]["median"])
            base_samples = left[stage].get("samples")
            candidate_samples = right[stage].get("samples")
            sample_status = (
                "available_both"
                if base_samples is not None and candidate_samples is not None
                else "unavailable_in_one_or_both_reports"
            )
            stages[stage] = {
                "baseline_runtime_median_seconds": base_runtime,
                "candidate_runtime_median_seconds": candidate_runtime,
                "runtime_ratio_candidate_over_baseline": candidate_runtime / base_runtime,
                "baseline_tracemalloc_median_bytes": int(base_memory),
                "candidate_tracemalloc_median_bytes": int(candidate_memory),
                "memory_ratio_candidate_over_baseline": (
                    candidate_memory / base_memory if base_memory else None
                ),
                "memory_ratio_status": "defined" if base_memory else "undefined_baseline_zero",
                "sample_dispersion_status": sample_status,
                "baseline_sample_count": len(base_samples) if base_samples is not None else None,
                "candidate_sample_count": len(candidate_samples) if candidate_samples is not None else None,
                "baseline_runtime_mad_seconds": (
                    _median_absolute_deviation([float(item["runtime_seconds"]) for item in base_samples])
                    if base_samples is not None else None
                ),
                "candidate_runtime_mad_seconds": (
                    _median_absolute_deviation([float(item["runtime_seconds"]) for item in candidate_samples])
                    if candidate_samples is not None else None
                ),
                "baseline_memory_mad_bytes": (
                    _median_absolute_deviation([float(item["tracemalloc_peak_bytes"]) for item in base_samples])
                    if base_samples is not None else None
                ),
                "candidate_memory_mad_bytes": (
                    _median_absolute_deviation([float(item["tracemalloc_peak_bytes"]) for item in candidate_samples])
                    if candidate_samples is not None else None
                ),
            }
        comparisons.append({
            "workload": dict(zip(WORKLOAD_FIELDS, key)),
            "stages": stages,
        })
    return {
        "comparison": "imia_tic_benchmark_comparison_v1",
        "ratio_convention": "candidate divided by baseline; below 1.0 means lower measured value",
        "baseline_environment": base_env,
        "candidate_environment": candidate_env,
        "baseline_source_revision": baseline.get("source_revision"),
        "candidate_source_revision": candidate.get("source_revision"),
        "source_revision_metadata_status": (
            "available_both"
            if baseline.get("source_revision") and candidate.get("source_revision")
            else "unavailable_in_one_or_both_reports"
        ),
        "environment_identical": base_env == candidate_env,
        "methodology_identical_for_required_fields": True,
        "interpretation": (
            "Descriptive paired measurements only. Environment differences are not normalized; "
            "ratios do not establish causation, statistical significance, or a portable performance claim. "
            "MAD is descriptive run-to-run dispersion, not a confidence interval. Memory covers tracemalloc Python allocations, not native allocations."
        ),
        "comparisons": comparisons,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = compare_reports(load_report(args.baseline), load_report(args.candidate))
    except ValueError as exc:
        parser.error(str(exc))
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")


if __name__ == "__main__":
    main()
