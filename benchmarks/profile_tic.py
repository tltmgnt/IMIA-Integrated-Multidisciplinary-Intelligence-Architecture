"""Opt-in cProfile reports for bounded TIC workloads.

Run from the repository root:
    python benchmarks/profile_tic.py --sizes 8 10 --dimensions 2 3 --output tic-profile.json

Profiling is intentionally separate from timed benchmarks because profiler
instrumentation changes execution cost.
"""
from __future__ import annotations

import argparse
import cProfile
import os
import json
import platform
import pstats
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from imia.tic import persistent_homology, vietoris_rips_filtration  # noqa: E402


def point_cloud(size: int, dimension: int, seed: int) -> list[tuple[float, ...]]:
    rng = random.Random(seed)
    return [tuple(rng.random() for _ in range(dimension)) for _ in range(size)]


def profile_operation(operation, *, limit: int = 25) -> dict:
    """Profile one invocation and return cumulative-time function summaries."""
    profiler = cProfile.Profile()
    profiler.runcall(operation)
    stats = pstats.Stats(profiler)
    rows = []
    for (filename, line, function), (primitive, calls, self_time, cumulative, _callers) in sorted(
        stats.stats.items(), key=lambda item: item[1][3], reverse=True
    )[:limit]:
        try:
            display_file = str(Path(filename).resolve().relative_to(ROOT))
        except ValueError:
            display_file = filename
        rows.append({
            "file": display_file,
            "line": line,
            "function": function,
            "primitive_calls": primitive,
            "calls": calls,
            "self_seconds": self_time,
            "cumulative_seconds": cumulative,
        })
    return {
        "total_calls": stats.total_calls,
        "primitive_calls": stats.prim_calls,
        "total_profiled_seconds": stats.total_tt,
        "top_functions_by_cumulative_time": rows,
    }


def profile_case(size: int, dimension: int, seed: int) -> dict:
    points = point_cloud(size, dimension, seed)
    threshold = dimension ** 0.5
    budgets = {
        "max_points": 32,
        "max_simplices": 20000,
        "max_pairwise_distances": 10000,
        "max_candidate_simplices": 250000,
    }

    def build():
        return vietoris_rips_filtration(
            points,
            max_edge_length=threshold,
            max_dimension=2,
            **budgets,
        )

    filtration = build()

    def reduce():
        return persistent_homology(filtration["filtered_simplices"])

    def combined():
        persistent_homology(build()["filtered_simplices"])

    return {
        "case_seed": seed,
        "point_count": size,
        "coordinate_dimension": dimension,
        "homology_dimension_cap": 2,
        "simplex_count": len(filtration["filtered_simplices"]),
        "resource_budgets": budgets,
        "filtration_build": profile_operation(build),
        "persistence_reduction": profile_operation(reduce),
        "combined_pipeline": profile_operation(combined),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", nargs="+", type=int, default=[8, 10])
    parser.add_argument("--dimensions", nargs="+", type=int, default=[2, 3])
    parser.add_argument("--seed", type=int, default=20261223)
    parser.add_argument(
        "--source-revision",
        default=os.environ.get("GITHUB_SHA") or "unknown",
        help="Source commit/revision represented by this profile report",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if any(size < 2 or size > 32 for size in args.sizes):
        parser.error("--sizes must be between 2 and 32")
    if any(dimension < 1 or dimension > 3 for dimension in args.dimensions):
        parser.error("--dimensions must be between 1 and 3")

    report = {
        "profile": "imia_tic_reference_backend_cprofile_v1",
        "source_revision": args.source_revision,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "python": sys.version,
            "implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "processor": platform.processor() or None,
        },
        "methodology": {
            "profiler": "cProfile",
            "sort_order": "cumulative_time_descending",
            "top_functions_per_stage": 25,
            "seed": args.seed,
            "workload": "deterministic uniform clouds; full edge threshold; Rips dimension capped at 2",
            "timings_are_benchmark_grade": False,
        },
        "cases": [
            profile_case(size, dimension, args.seed + size * 101 + dimension)
            for dimension in args.dimensions
            for size in args.sizes
        ],
        "interpretation": (
            "Use function rankings to guide investigation only. cProfile instrumentation "
            "changes runtime; these timings are not comparable to unprofiled benchmarks."
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote TIC profile report to {args.output}")


if __name__ == "__main__":
    main()
