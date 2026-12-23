"""Reproducible, bounded runtime and memory benchmarks for the TIC reference backend.

Run from the repository root:
    python benchmarks/benchmark_tic.py --repeats 5 --sizes 6 8 10 12

This is an opt-in benchmark, not a correctness test or CI performance gate.
Results are descriptive measurements for the current machine and Python build.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import random
import statistics
import sys
import time
import tracemalloc
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from imia.tic import persistent_homology, vietoris_rips_filtration  # noqa: E402


def point_cloud(size: int, dimension: int, seed: int) -> list[tuple[float, ...]]:
    """Create a deterministic, non-degenerate cloud in the unit cube."""
    rng = random.Random(seed)
    return [tuple(rng.random() for _ in range(dimension)) for _ in range(size)]


def measure(operation, repeats: int) -> dict:
    """Warm once, then report wall-clock distribution and traced peak memory."""
    operation()
    elapsed = []
    peaks = []
    samples = []
    for _ in range(repeats):
        tracemalloc.start()
        start = time.perf_counter()
        operation()
        elapsed.append(time.perf_counter() - start)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        peaks.append(peak)
        samples.append({
            "runtime_seconds": elapsed[-1],
            "tracemalloc_peak_bytes": peak,
        })
    return {
        "repeats": repeats,
        "samples": samples,
        "runtime_seconds": {
            "min": min(elapsed),
            "median": statistics.median(elapsed),
            "max": max(elapsed),
        },
        "tracemalloc_peak_bytes": {
            "median": int(statistics.median(peaks)),
            "max": max(peaks),
        },
    }


def benchmark_case(size: int, dimension: int, repeats: int, seed: int, metric: str, threshold_fraction: float) -> dict:
    points = point_cloud(size, dimension, seed)
    # Unit-cube diameter is sqrt(d) for Euclidean and d for Manhattan.
    # The fraction exposes sparse-to-dense filtration workloads reproducibly.
    diameter = dimension ** 0.5 if metric == "euclidean" else float(dimension)
    threshold = diameter * threshold_fraction

    def build():
        return vietoris_rips_filtration(
            points,
            max_edge_length=threshold,
            max_dimension=2,
            metric=metric,
            max_points=32,
            max_simplices=20000,
            max_pairwise_distances=10000,
            max_candidate_simplices=250000,
        )

    filtration = build()

    def reduce_persistence():
        return persistent_homology(filtration["filtered_simplices"])

    return {
        "case_seed": seed,
        "point_count": size,
        "coordinate_dimension": dimension,
        "metric": metric,
        "threshold_fraction_of_unit_cube_diameter": threshold_fraction,
        "homology_dimension_cap": 2,
        "edge_threshold": threshold,
        "simplex_count": len(filtration["filtered_simplices"]),
        "pairwise_distance_count": filtration.get("pairwise_distance_count"),
        "filtration_build": measure(build, repeats),
        "persistence_reduction": measure(reduce_persistence, repeats),
        "combined_pipeline": measure(lambda: persistent_homology(build()["filtered_simplices"]), repeats),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", nargs="+", type=int, default=[6, 8, 10, 12])
    parser.add_argument("--dimensions", nargs="+", type=int, default=[2, 3])
    parser.add_argument("--metrics", nargs="+", choices=["euclidean", "manhattan"], default=["euclidean"])
    parser.add_argument("--threshold-fractions", nargs="+", type=float, default=[1.0], help="Fractions of the unit-cube metric diameter")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seed", type=int, default=20261223)
    parser.add_argument(
        "--source-revision",
        default=os.environ.get("GITHUB_SHA") or "unknown",
        help="Source commit/revision represented by this benchmark report",
    )
    parser.add_argument("--output", type=Path, help="Optional path for the JSON report (stdout remains unchanged when omitted)")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")
    if any(size < 2 or size > 32 for size in args.sizes):
        parser.error("--sizes must be between 2 and 32 (the TIC default point budget)")
    if any(dimension < 1 or dimension > 3 for dimension in args.dimensions):
        parser.error("--dimensions must be between 1 and 3")
    if any(not 0 < fraction <= 1 for fraction in args.threshold_fractions):
        parser.error("--threshold-fractions must be in (0, 1]")

    report = {
        "benchmark": "imia_tic_reference_backend_v1",
        "source_revision": args.source_revision,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "python": sys.version,
            "implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "processor": platform.processor() or None,
        },
        "methodology": {
            "seed": args.seed,
            "warmup_runs_per_operation": 1,
            "repeats": args.repeats,
            "runtime_clock": "time.perf_counter",
            "memory_measurement": "tracemalloc peak Python allocations; excludes native allocations",
            "workload": "deterministic uniform unit-cube point clouds; metric and edge threshold fraction swept; Rips dimension capped at 2",
            "resource_budgets": {
                "max_points": 32,
                "max_simplices": 20000,
                "max_pairwise_distances": 10000,
                "max_candidate_simplices": 250000,
            },
        },
        "cases": [
            benchmark_case(size, dimension, args.repeats, args.seed + size * 101 + dimension, metric, fraction)
            for dimension in args.dimensions
            for metric in args.metrics
            for fraction in args.threshold_fractions
            for size in args.sizes
        ],
        "interpretation": (
            "Machine-specific descriptive measurements, not performance guarantees. "
            "tracemalloc excludes native allocations. No optimization decision should "
            "be based on a single machine or run."
        ),
    }
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")


if __name__ == "__main__":
    main()
