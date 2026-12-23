"""Known-truth coverage diagnostics for the iid Rips persistence bootstrap.

The evaluator samples with replacement from explicit finite synthetic
populations, compares each sample diagram with the exact finite-population
diagram, and checks whether a bootstrap-derived empirical radius contains
that discrepancy. Coverage is an empirical benchmark diagnostic only.
"""
from __future__ import annotations

import random
from collections.abc import Sequence
from math import cos, pi, sin, sqrt

from .point_cloud_uncertainty import SCHEMA, PointCloudUncertainty
from .tic import (
    compare_persistence_diagrams,
    persistent_homology,
    vietoris_rips_filtration,
)
from .tic_uncertainty import bootstrap_vietoris_rips_persistence


def synthetic_population_scenarios() -> list[dict]:
    """Return small, deterministic finite populations with contrasting geometry.

    These define finite-population sampling frames, not continuous manifolds
    or claims about arbitrary point-cloud distributions.
    """
    circle = [
        (cos(2.0 * pi * index / 12), sin(2.0 * pi * index / 12))
        for index in range(12)
    ]
    two_cluster = [
        (-1.0 + dx, dy)
        for dx, dy in ((-0.18, -0.12), (-0.08, 0.12), (0.04, -0.05),
                       (0.13, 0.09), (0.19, -0.14), (0.0, 0.18))
    ] + [
        (1.0 + dx, dy)
        for dx, dy in ((-0.17, 0.13), (-0.09, -0.11), (0.02, 0.04),
                       (0.11, -0.16), (0.18, 0.10), (0.0, -0.02))
    ]
    grid = [(float(x), float(y)) for x in range(4) for y in range(3)]
    return [
        {"scenario_id": "regular_circle_12", "points": circle},
        {"scenario_id": "two_compact_clusters_12", "points": two_cluster},
        {"scenario_id": "rectangular_grid_12", "points": grid},
    ]


def _truth_diagram(points, *, max_dimension, max_points, max_simplices):
    diameter = max(
        (sqrt(sum((a - b) ** 2 for a, b in zip(left, right)))
         for index, left in enumerate(points) for right in points[index + 1:]),
        default=0.0,
    )
    filtration = vietoris_rips_filtration(
        points,
        max_edge_length=diameter,
        max_dimension=max_dimension,
        metric="euclidean",
        max_points=max_points,
        max_simplices=max_simplices,
        max_candidate_simplices=1_000_000,
    )
    report = persistent_homology(filtration["filtered_simplices"])
    report["intervals"] = [
        interval for interval in report["intervals"]
        if interval["dimension"] < filtration["max_dimension"]
    ]
    return report


def _empirical_quantile(values: Sequence[float], probability: float):
    ordered = sorted(values)
    if not ordered:
        return None
    position = (len(ordered) - 1) * probability
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1.0 - fraction) + ordered[upper] * fraction


def _wilson_interval(successes: int, trials: int, confidence_z: float = 1.959963984540054):
    if trials <= 0:
        return None
    proportion = successes / trials
    z2 = confidence_z * confidence_z
    denominator = 1.0 + z2 / trials
    center = (proportion + z2 / (2.0 * trials)) / denominator
    half_width = (
        confidence_z
        * sqrt(proportion * (1.0 - proportion) / trials + z2 / (4.0 * trials * trials))
        / denominator
    )
    return [max(0.0, center - half_width), min(1.0, center + half_width)]


def evaluate_iid_bootstrap_coverage(
    scenarios: Sequence[dict],
    *,
    sample_sizes: Sequence[int] = (6, 9),
    trials: int = 20,
    replicates: int = 100,
    seed: int = 20261223,
    nominal_coverage: float = 0.95,
    max_dimension: int = 2,
    max_points: int = 32,
    max_simplices: int = 10000,
) -> dict:
    """Measure empirical coverage of a bootstrap radius on known finite truths.

    For each Monte Carlo trial, draw an iid sample with replacement from the
    supplied finite population. Construct the exact population persistence
    diagram, then compute the sample's iid bootstrap distribution of
    bottleneck distances to bootstrap resamples. The trial is covered only if
    all bootstrap distances are finite and the nominal-level empirical radius
    contains the sample-to-population bottleneck discrepancy.

    The Wilson interval quantifies Monte Carlo uncertainty in the observed
    coverage proportion. It is not a confidence interval for a persistence
    diagram, a population topology, or any real-world scientific target.
    """
    if not isinstance(scenarios, (list, tuple)) or not scenarios:
        raise ValueError("scenarios must be a non-empty sequence")
    if not isinstance(sample_sizes, (list, tuple)) or not sample_sizes:
        raise ValueError("sample_sizes must be a non-empty sequence")
    if isinstance(trials, bool) or not isinstance(trials, int) or trials < 1:
        raise ValueError("trials must be a positive integer")
    if isinstance(replicates, bool) or not isinstance(replicates, int) or not 2 <= replicates <= 2000:
        raise ValueError("replicates must be an integer from 2 through 2000")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    if not 0.0 < nominal_coverage < 1.0:
        raise ValueError("nominal_coverage must be strictly between zero and one")
    if isinstance(max_dimension, bool) or not isinstance(max_dimension, int) or max_dimension < 1:
        raise ValueError("max_dimension must be a positive simplex dimension")

    normalized = []
    scenario_ids = set()
    for index, scenario in enumerate(scenarios):
        if not isinstance(scenario, dict):
            raise TypeError(f"scenarios[{index}] must be an object")
        scenario_id = scenario.get("scenario_id")
        points = scenario.get("points")
        if not isinstance(scenario_id, str) or not scenario_id.strip() or scenario_id in scenario_ids:
            raise ValueError("scenario_id values must be non-empty and unique")
        if not isinstance(points, (list, tuple)) or len(points) < 2:
            raise ValueError(f"scenario {scenario_id} requires at least two population points")
        rows = [tuple(float(value) for value in point) for point in points]
        dimension = len(rows[0])
        if dimension < 1 or any(len(row) != dimension for row in rows):
            raise ValueError(f"scenario {scenario_id} must have rectangular point coordinates")
        if len(rows) > max_points:
            raise ValueError(f"scenario {scenario_id} exceeds max_points={max_points}")
        scenario_ids.add(scenario_id)
        normalized.append((scenario_id, rows))

    sizes = []
    for size in sample_sizes:
        if isinstance(size, bool) or not isinstance(size, int) or size < 2 or size > max_points:
            raise ValueError("sample sizes must be integers from 2 through max_points")
        sizes.append(size)

    rng = random.Random(seed)
    scenario_results = []
    for scenario_id, population in normalized:
        truth = _truth_diagram(
            population,
            max_dimension=max_dimension,
            max_points=max_points,
            max_simplices=max_simplices,
        )
        size_results = []
        for sample_size in sizes:
            outcomes = []
            covered_count = 0
            for trial_index in range(trials):
                sample_indices = [rng.randrange(len(population)) for _ in range(sample_size)]
                sample = [population[index] for index in sample_indices]
                contract = PointCloudUncertainty.from_dict({
                    "schema": SCHEMA,
                    "point_count": sample_size,
                    "coordinate_dimension": len(population[0]),
                    "coordinate_unit": "synthetic_unit",
                    "coordinate_error_bounds": None,
                    "sampling_design": "probability",
                    "sampling_scheme": "simple_random_with_replacement",
                    "missingness": "none",
                    "dependence": "independent",
                })
                bootstrap_seed = rng.randrange(0, 2**32)
                bootstrap = bootstrap_vietoris_rips_persistence(
                    sample,
                    contract,
                    replicates=replicates,
                    seed=bootstrap_seed,
                    max_dimension=max_dimension,
                    max_points=max_points,
                    max_simplices=max_simplices,
                )
                sample_truth_distance = compare_persistence_diagrams(
                    bootstrap["reference_persistence_diagram"], truth
                )["distance"]
                distance_summary = bootstrap["distance_summary"]
                finite_bootstrap_distances = [
                    item["bottleneck_distance"]
                    for item in bootstrap["resamples"]
                    if item["bottleneck_distance"] is not None
                ]
                has_infinite = distance_summary["infinite_count"] > 0
                radius = (
                    _empirical_quantile(finite_bootstrap_distances, nominal_coverage)
                    if finite_bootstrap_distances and not has_infinite
                    else None
                )
                radius_status = (
                    "finite_empirical_radius"
                    if radius is not None
                    else "unbounded_or_unavailable"
                )
                covered = (
                    sample_truth_distance is not None
                    and radius is not None
                    and sample_truth_distance <= radius
                )
                if covered:
                    covered_count += 1
                outcomes.append({
                    "trial": trial_index,
                    "sample_indices": sample_indices,
                    "bootstrap_seed": bootstrap_seed,
                    "sample_to_population_bottleneck_distance": sample_truth_distance,
                    "bootstrap_radius_quantile": nominal_coverage,
                    "bootstrap_radius": radius,
                    "bootstrap_infinite_replicate_count": distance_summary["infinite_count"],
                    "radius_status": radius_status,
                    "covered": covered,
                })
            size_results.append({
                "sample_size": sample_size,
                "trial_count": trials,
                "covered_count": covered_count,
                "empirical_coverage": covered_count / trials,
                "coverage_monte_carlo_wilson_95": _wilson_interval(covered_count, trials),
                "nominal_coverage": nominal_coverage,
                "bootstrap_radius_quantile": nominal_coverage,
                "nonfinite_or_unavailable_radius_count": sum(
                    outcome["radius_status"] != "finite_empirical_radius"
                    for outcome in outcomes
                ),
                "outcomes": outcomes,
            })
        scenario_results.append({
            "scenario_id": scenario_id,
            "population_size": len(population),
            "coordinate_dimension": len(population[0]),
            "population_truth_diagram": truth,
            "sample_size_results": size_results,
        })

    return {
        "analysis": "imia_rips_bootstrap_known_truth_coverage_v1",
        "seed": seed,
        "replicates_per_trial": replicates,
        "trials_per_scenario_sample_size": trials,
        "metric": "euclidean",
        "coefficient_field": "GF(2)",
        "max_simplex_dimension": max_dimension,
        "filtration": "complete_edge_range_vietoris_rips",
        "sampling_model": "iid simple random sampling with replacement from finite synthetic population",
        "coverage_definition": (
            "covered iff the finite bootstrap empirical quantile radius contains "
            "the bottleneck distance from the sampled diagram to the exact finite-population diagram"
        ),
        "monte_carlo_interval": "Wilson 95% interval for the empirical coverage proportion only",
        "scientific_truth_established": False,
        "real_world_calibration_established": False,
        "limitations": [
            "finite synthetic populations only; no continuous-population or real-data claim",
            "coverage is conditional on these scenarios, sample sizes, and bootstrap settings",
            "bootstrap radii are empirical diagnostics, not validated confidence intervals",
            "trials with any infinite bootstrap distance have no finite radius and count as uncovered",
            "coordinate measurement error, dependence, stratification, missingness, and finite-population corrections are not modeled",
            "the finite-population diagram is the benchmark truth for this test only",
        ],
        "scenarios": scenario_results,
    }
