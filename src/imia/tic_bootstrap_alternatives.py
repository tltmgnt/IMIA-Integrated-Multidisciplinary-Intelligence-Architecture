"""Held-out comparison of Rips persistence uncertainty-radius diagnostics.

All reported radii are empirical diagnostics. This module does not assert
that any candidate is a confidence procedure or is calibrated.
"""
from __future__ import annotations

import random
from math import cos, isfinite, pi, sin
from typing import Sequence

from .point_cloud_uncertainty import SCHEMA, PointCloudUncertainty
from .tic import compare_persistence_diagrams
from .tic_bootstrap_validation import (
    _empirical_quantile,
    _truth_diagram,
    _wilson_interval,
)
from .tic_uncertainty import bootstrap_vietoris_rips_persistence


def heldout_population_scenarios() -> list[dict]:
    """Return exact, deterministic 16-point geometries predeclared in W2.7."""
    ellipse = [
        (2.0 * cos(2.0 * pi * i / 16), 0.8 * sin(2.0 * pi * i / 16))
        for i in range(16)
    ]
    square_grid = [(float(x), float(y)) for x in range(4) for y in range(4)]
    offsets_a = [
        (-0.18, -0.12), (-0.08, 0.12), (0.04, -0.05), (0.13, 0.09),
        (0.19, -0.14), (0.00, 0.18), (-0.15, 0.04), (0.09, -0.19),
    ]
    offsets_b = [
        (-0.17, 0.13), (-0.09, -0.11), (0.02, 0.04), (0.11, -0.16),
        (0.18, 0.10), (0.00, -0.02), (-0.14, -0.05), (0.08, 0.18),
    ]
    clusters = [(-1.5 + x, y) for x, y in offsets_a] + [
        (1.5 + x, y) for x, y in offsets_b
    ]
    # A 16-point, 240-degree arc with a small radial modulation creates a
    # crescent-like finite population without closing the arc into a circle.
    crescent = [
        ((1.0 + 0.18 * sin(2.0 * theta)) * cos(theta),
         (0.72 + 0.12 * cos(theta)) * sin(theta))
        for theta in (-2.0 * pi / 3 + (4.0 * pi / 3) * i / 15 for i in range(16))
    ]
    return [
        {"scenario_id": "ellipse_16_2_to_0_8", "points": ellipse},
        {"scenario_id": "square_grid_4x4", "points": square_grid},
        {"scenario_id": "two_separated_clusters_16", "points": clusters},
        {"scenario_id": "crescent_arc_16", "points": crescent},
    ]


def _contract(sample):
    return PointCloudUncertainty.from_dict({
        "schema": SCHEMA,
        "point_count": len(sample),
        "coordinate_dimension": len(sample[0]),
        "coordinate_unit": "synthetic_unit",
        "coordinate_error_bounds": None,
        "sampling_design": "probability",
        "sampling_scheme": "simple_random_with_replacement",
        "missingness": "none",
        "dependence": "independent",
    })


def _diagram(points, *, max_dimension, max_points, max_simplices):
    return _truth_diagram(
        points, max_dimension=max_dimension,
        max_points=max_points, max_simplices=max_simplices,
    )


def _radius(distances, probability):
    if not distances or any(value is None for value in distances):
        return None
    return _empirical_quantile(distances, probability)


def evaluate_heldout_alternatives(
    scenarios: Sequence[dict],
    *,
    sample_sizes: Sequence[int] = (8, 12),
    trials: int = 200,
    replicates: int = 500,
    seed: int = 2026122307,
    nominal_coverage: float = 0.95,
    max_dimension: int = 2,
    max_points: int = 32,
    max_simplices: int = 10000,
) -> dict:
    """Compare iid bootstrap, m-out-of-n subsampling and delete-one jackknife.

    Trial samples are shared across candidates. Each stochastic method gets a
    deterministic independent seed. m=floor(0.8n); subsets are drawn without
    replacement within each replicate, with replicate draws themselves made
    with replacement from the set of possible subsets. Jackknife reports both
    the maximum and empirical nominal-quantile leave-one-out distances.
    """
    if not isinstance(scenarios, (list, tuple)) or not scenarios:
        raise ValueError("scenarios must be a non-empty sequence")
    if isinstance(trials, bool) or not isinstance(trials, int) or trials < 1:
        raise ValueError("trials must be a positive integer")
    if isinstance(replicates, bool) or not isinstance(replicates, int) or not 2 <= replicates <= 2000:
        raise ValueError("replicates must be an integer from 2 through 2000")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    if isinstance(nominal_coverage, bool) or not isinstance(nominal_coverage, (int, float)) or not 0 < nominal_coverage < 1:
        raise ValueError("nominal_coverage must be strictly between zero and one")
    if isinstance(max_dimension, bool) or not isinstance(max_dimension, int) or max_dimension < 1:
        raise ValueError("max_dimension must be a positive simplex dimension")
    if isinstance(max_points, bool) or not isinstance(max_points, int) or max_points < 16:
        raise ValueError("max_points must be an integer of at least 16")
    if isinstance(max_simplices, bool) or not isinstance(max_simplices, int) or max_simplices < 1:
        raise ValueError("max_simplices must be a positive integer")
    if not isinstance(sample_sizes, (list, tuple)) or not sample_sizes:
        raise ValueError("sample_sizes must be a non-empty sequence")

    normalized = []
    seen = set()
    for scenario in scenarios:
        if not isinstance(scenario, dict):
            raise TypeError("each scenario must be an object")
        sid, points = scenario.get("scenario_id"), scenario.get("points")
        if not isinstance(sid, str) or not sid or sid in seen:
            raise ValueError("scenario IDs must be non-empty and unique")
        if not isinstance(points, (list, tuple)) or len(points) != 16:
            raise ValueError("W2.7 held-out scenarios must contain 16 two-dimensional points")
        try:
            rows = [tuple(float(v) for v in row) for row in points]
        except (TypeError, ValueError) as exc:
            raise ValueError("scenario points must contain finite numeric coordinates") from exc
        if any(len(row) != 2 or any(not isfinite(value) for value in row) for row in rows):
            raise ValueError("W2.7 held-out scenarios must contain finite 2D coordinates")
        seen.add(sid)
        normalized.append((sid, rows))
    sizes = list(sample_sizes)
    if not sizes or any(isinstance(n, bool) or not isinstance(n, int) or n < 2 or n > 16 for n in sizes):
        raise ValueError("sample sizes must be integers from 2 through 16")

    rng = random.Random(seed)
    results = []
    for sid, population in normalized:
        truth = _diagram(population, max_dimension=max_dimension,
                         max_points=max_points, max_simplices=max_simplices)
        cells = []
        for n in sizes:
            method_outcomes = {
                "iid_bootstrap": [],
                "m_out_of_n_subsampling": [],
                "delete_one_jackknife": [],
                "delete_one_jackknife_max": [],
            }
            for trial in range(trials):
                indices = [rng.randrange(16) for _ in range(n)]
                sample = [population[i] for i in indices]
                observed = _diagram(sample, max_dimension=max_dimension,
                                    max_points=max_points, max_simplices=max_simplices)
                target_distance = compare_persistence_diagrams(observed, truth)["distance"]

                bootstrap_seed = rng.randrange(2**32)
                boot = bootstrap_vietoris_rips_persistence(
                    sample, _contract(sample), replicates=replicates,
                    seed=bootstrap_seed, max_dimension=max_dimension,
                    max_points=max_points, max_simplices=max_simplices,
                )
                boot_distances = [x["bottleneck_distance"] for x in boot["resamples"]]
                boot_radius = _radius(boot_distances, nominal_coverage)
                method_outcomes["iid_bootstrap"].append({
                    "trial": trial, "sample_indices": indices,
                    "method_seed": bootstrap_seed, "resampling_distances": boot_distances,
                    "radius": boot_radius, "target_distance": target_distance,
                    "covered": boot_radius is not None and target_distance is not None and target_distance <= boot_radius,
                    "unavailable_radius": boot_radius is None,
                })

                m = max(1, int(0.8 * n))
                subsample_seed = rng.randrange(2**32)
                sub_rng = random.Random(subsample_seed)
                sub_distances = []
                for _ in range(replicates):
                    chosen = sub_rng.sample(range(n), m)
                    subset = [sample[i] for i in chosen]
                    sub_diagram = _diagram(subset, max_dimension=max_dimension,
                                           max_points=max_points, max_simplices=max_simplices)
                    sub_distances.append(compare_persistence_diagrams(sub_diagram, observed)["distance"])
                sub_radius = _radius(sub_distances, nominal_coverage)
                method_outcomes["m_out_of_n_subsampling"].append({
                    "trial": trial, "sample_indices": indices, "method_seed": subsample_seed,
                    "m": m, "resampling_distances": sub_distances, "radius": sub_radius,
                    "target_distance": target_distance,
                    "covered": sub_radius is not None and target_distance is not None and target_distance <= sub_radius,
                    "unavailable_radius": sub_radius is None,
                })

                jackknife_distances = []
                for omitted in range(n):
                    leave_one_out = sample[:omitted] + sample[omitted + 1:]
                    loo_diagram = _diagram(leave_one_out, max_dimension=max_dimension,
                                           max_points=max_points, max_simplices=max_simplices)
                    jackknife_distances.append(compare_persistence_diagrams(loo_diagram, observed)["distance"])
                jack_radius = _radius(jackknife_distances, nominal_coverage)
                jack_max = max(jackknife_distances) if jackknife_distances and all(
                    value is not None for value in jackknife_distances
                ) else None
                for method, radius in (
                    ("delete_one_jackknife", jack_radius),
                    ("delete_one_jackknife_max", jack_max),
                ):
                    method_outcomes[method].append({
                        "trial": trial, "sample_indices": indices,
                        "resampling_distances": jackknife_distances, "radius": radius,
                        "target_distance": target_distance,
                        "covered": radius is not None and target_distance is not None and target_distance <= radius,
                        "unavailable_radius": radius is None,
                    })

            summaries = []
            for method, outcomes in method_outcomes.items():
                successes = sum(item["covered"] for item in outcomes)
                summaries.append({
                    "method": method, "trial_count": trials, "covered_count": successes,
                    "empirical_coverage": successes / trials,
                    "coverage_monte_carlo_wilson_95": _wilson_interval(successes, trials),
                    "unavailable_radius_count": sum(item["unavailable_radius"] for item in outcomes),
                    "radius_summary": {
                        "finite_count": sum(item["radius"] is not None for item in outcomes),
                        "minimum": min((item["radius"] for item in outcomes if item["radius"] is not None), default=None),
                        "q25": _empirical_quantile([item["radius"] for item in outcomes if item["radius"] is not None], 0.25),
                        "median": _empirical_quantile([item["radius"] for item in outcomes if item["radius"] is not None], 0.5),
                        "q75": _empirical_quantile([item["radius"] for item in outcomes if item["radius"] is not None], 0.75),
                        "maximum": max((item["radius"] for item in outcomes if item["radius"] is not None), default=None),
                    },
                    "outcomes": outcomes,
                })
            cells.append({"sample_size": n, "method_results": summaries})
        results.append({"scenario_id": sid, "population_size": 16,
                        "population_truth_diagram": truth, "sample_size_results": cells})

    return {
        "analysis": "imia_rips_heldout_alternative_comparison_v1",
        "report_schema_version": "1.0.0",
        "protocol": "docs/W2_7_HELDOUT_ALTERNATIVE_PROTOCOL.md",
        "seed": seed, "trials_per_cell": trials, "replicates_per_stochastic_trial": replicates,
        "nominal_radius_quantile": nominal_coverage, "sample_sizes": sizes,
        "metric": "euclidean", "coefficient_field": "GF(2)",
        "max_simplex_dimension": max_dimension,
        "filtration": "complete_edge_range_vietoris_rips",
        "sampling_model": "iid with replacement from finite synthetic population",
        "subsampling_definition": "m=floor(0.8n), without replacement within replicate, no scaling",
        "jackknife_definition": "delete-one distances; empirical quantile and maximum are descriptive diagnostics",
        "scientific_truth_established": False, "real_world_calibration_established": False,
        "interpretation": "All candidate radii are descriptive diagnostics; Wilson intervals quantify Monte Carlo uncertainty in coverage proportions only.",
        "limitations": [
            "finite synthetic held-out populations only",
            "no candidate is established as a confidence procedure",
            "jackknife and subsampling radii have no assumed inferential interpretation",
            "non-finite or unavailable radii count as uncovered",
            "no coordinate measurement-error, dependence, missingness or complex-design modeling",
        ],
        "scenarios": results,
    }
