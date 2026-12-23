"""Conservative deterministic uncertainty propagation for Euclidean TIC distances.

Bounds are valid only under the declared per-coordinate absolute-error model:
each true coordinate differs from its supplied value by no more than its
corresponding bound. This module makes no probabilistic or confidence claim.
"""
from collections.abc import Sequence
from itertools import combinations
from math import fsum, isfinite, sqrt

from .point_cloud_uncertainty import PointCloudUncertainty


def _validated_points(points: Sequence[Sequence[float]], uncertainty: PointCloudUncertainty):
    try:
        rows = [tuple(row) for row in points]
    except (TypeError, ValueError) as exc:
        raise ValueError("points must be a rectangular numeric sequence") from exc
    if not rows or uncertainty.validate_for_points(rows):
        raise ValueError("point cloud shape does not match uncertainty contract")
    for row in rows:
        for value in row:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
                raise ValueError("point coordinates must be finite real numbers")
    return rows


def euclidean_distance_bounds(
    point_a: Sequence[float],
    point_b: Sequence[float],
    error_bound_a: Sequence[float],
    error_bound_b: Sequence[float],
) -> dict:
    """Bound true Euclidean distance given coordinate-wise absolute errors."""
    vectors = [tuple(v) for v in (point_a, point_b, error_bound_a, error_bound_b)]
    if not vectors or len({len(v) for v in vectors}) != 1 or not vectors[0]:
        raise ValueError("points and error bounds must have the same positive dimension")
    for vector in vectors[:2]:
        if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not isfinite(x)
               for x in vector):
            raise ValueError("point coordinates must be finite real numbers")
    for vector in vectors[2:]:
        if any(isinstance(x, bool) or not isinstance(x, (int, float))
               or not isfinite(x) or x < 0 for x in vector):
            raise ValueError("coordinate error bounds must be finite and non-negative")
    observed = sqrt(fsum((a - b) ** 2 for a, b in zip(vectors[0], vectors[1])))
    radius_a = sqrt(fsum(x * x for x in vectors[2]))
    radius_b = sqrt(fsum(x * x for x in vectors[3]))
    radius = radius_a + radius_b
    return {
        "estimate": observed,
        "lower": max(0.0, observed - radius),
        "upper": observed + radius,
        "metric": "euclidean",
        "bound_type": "deterministic_absolute",
        "assumption": "each true coordinate lies within its declared absolute-error bound",
    }


def vietoris_rips_edge_bounds(
    points: Sequence[Sequence[float]],
    uncertainty: PointCloudUncertainty,
) -> dict:
    """Return conservative distance/edge-filtration intervals for all pairs."""
    rows = _validated_points(points, uncertainty)
    if uncertainty.coordinate_error_bounds is None:
        return {
            "status": "unknown",
            "metric": "euclidean",
            "edge_count": len(rows) * (len(rows) - 1) // 2,
            "edges": None,
            "reason": "coordinate_error_bounds are unknown",
        }
    edges = []
    for i, j in combinations(range(len(rows)), 2):
        result = euclidean_distance_bounds(
            rows[i], rows[j],
            uncertainty.coordinate_error_bounds[i],
            uncertainty.coordinate_error_bounds[j],
        )
        edges.append({
            "vertices": [i, j],
            "filtration_value": result,
        })
    return {
        "status": "bounded",
        "metric": "euclidean",
        "edge_count": len(edges),
        "edges": edges,
        "bound_type": "deterministic_absolute",
        "assumption": "coordinate-wise absolute-error bounds hold for every point",
        "interpretation": (
            "Intervals bound true pairwise distances and hence Vietoris-Rips edge "
            "filtration values. They do not by themselves bound persistence intervals "
            "or establish a confidence level."
        ),
    }


def classify_rips_edges(edge_bounds: dict, threshold: float) -> dict:
    """Classify edges as definitely present, possibly present, or absent."""
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float))             or not isfinite(threshold) or threshold < 0:
        raise ValueError("threshold must be finite and non-negative")
    if not isinstance(edge_bounds, dict) or edge_bounds.get("status") not in {"bounded", "unknown"}:
        raise ValueError("edge_bounds must be a vietoris_rips_edge_bounds result")
    if edge_bounds["status"] == "unknown":
        return {
            "status": "unknown",
            "threshold": float(threshold),
            "definitely_present": None,
            "possibly_present": None,
            "absent": None,
        }
    definite, possible, absent = [], [], []
    for edge in edge_bounds["edges"]:
        interval = edge["filtration_value"]
        vertices = edge["vertices"]
        if interval["upper"] <= threshold:
            definite.append(vertices)
        elif interval["lower"] <= threshold:
            possible.append(vertices)
        else:
            absent.append(vertices)
    return {
        "status": "classified",
        "threshold": float(threshold),
        "definitely_present": definite,
        "possibly_present": possible,
        "absent": absent,
        "interpretation": (
            "Definitely present means every configuration allowed by the bounds "
            "has edge length at most the threshold. Possibly present means some "
            "allowed configurations do. Absent means every allowed configuration "
            "has edge length above the threshold."
        ),
    }


def vietoris_rips_persistence_stability_bound(
    points: Sequence[Sequence[float]],
    uncertainty: PointCloudUncertainty,
    *,
    complete_filtration: bool,
) -> dict:
    """Bound bottleneck movement of full Vietoris-Rips persistence diagrams.

    Assumes the same indexed vertices are paired between the observed and true
    clouds, the Euclidean metric and coefficient field are unchanged, and the
    caller explicitly asserts that a full (untruncated in edge length) Rips filtration is used. If each point's
    true coordinates lie within its declared coordinate-wise absolute bounds,
    its Euclidean displacement is at most its L2 error radius r_i. The identity
    correspondence gives d_GH <= max_i(r_i); Rips stability then gives a
    bottleneck upper bound of 2 * max_i(r_i).

    This is a deterministic theorem-based bound, not a confidence interval.
    It does not apply to a finite edge cutoff, changed vertex correspondence,
    changed metric, or unknown coordinate bounds.
    """
    rows = _validated_points(points, uncertainty)
    if not isinstance(complete_filtration, bool):
        raise ValueError("complete_filtration must be a boolean")  # noqa: TRY004
    if not complete_filtration:
        raise ValueError("persistence stability bound requires a full, untruncated Rips filtration")
    if uncertainty.coordinate_error_bounds is None:
        return {
            "status": "unknown",
            "metric": "euclidean",
            "bottleneck_upper_bound": None,
            "point_displacement_upper_bound": None,
            "pairwise_distance_change_upper_bound": None,
            "reason": "coordinate_error_bounds are unknown",
        }

    point_radii = [
        sqrt(fsum(value * value for value in row))
        for row in uncertainty.coordinate_error_bounds
    ]
    epsilon = max(point_radii, default=0.0)
    return {
        "status": "bounded",
        "metric": "euclidean",
        "point_count": len(rows),
        "point_displacement_upper_bound": epsilon,
        "pairwise_distance_change_upper_bound": 2.0 * epsilon,
        "bottleneck_upper_bound": 2.0 * epsilon,
        "bound_type": "deterministic_absolute_rips_stability",
        "assumptions": [
            "same indexed vertices define the correspondence between observed and true clouds",
            "each true coordinate lies within its declared absolute-error bound",
            "Euclidean metric and coefficient field are unchanged",
            "full Vietoris-Rips filtration is used without a finite edge cutoff",
        ],
        "interpretation": (
            "For each homological dimension, the bottleneck distance between the "
            "observed and true full-filtration persistence diagrams is at most "
            "2 times the largest per-point Euclidean error radius."
        ),
        "statistical_confidence": None,
        "scientific_truth_established": False,
    }


def _empirical_quantile(values, probability):
    """Linear-interpolated empirical quantile; descriptive, not inferential."""
    ordered = sorted(values)
    if not ordered:
        return None
    position = (len(ordered) - 1) * probability
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1.0 - fraction) + ordered[upper] * fraction


def bootstrap_vietoris_rips_persistence(
    points: Sequence[Sequence[float]],
    uncertainty: PointCloudUncertainty,
    *,
    replicates: int = 200,
    seed: int,
    max_dimension: int = 2,
    max_points: int = 32,
    max_simplices: int = 10000,
    max_candidate_simplices: int = 1000000,
) -> dict:
    """Run a reproducible iid nonparametric bootstrap for Rips persistence.

    Supported only for a declared probability sample that is explicitly
    simple-random-with-replacement, independent, and has no missingness.
    Each bootstrap replicate resamples whole point rows with replacement,
    preserving within-point coordinate vectors. The reference and replicate
    diagrams use the complete Euclidean edge range and the same Rips
    simplex-dimension cap. Homology dimensions strictly below that cap are
    reported so deaths are represented by included cofaces.

    The result retains sampled row indices and bottleneck distances for replay.
    Percentiles summarize the finite empirical bootstrap distances only; they
    are not confidence intervals and do not establish population topology.
    Coordinate measurement-error bounds and other measurement uncertainty are
    not propagated by this procedure.
    """
    import random

    rows = _validated_points(points, uncertainty)
    if len(rows) < 2:
        raise ValueError("bootstrap persistence requires at least two sampled points")
    if uncertainty.sampling_design != "probability":
        raise ValueError("bootstrap requires sampling_design='probability'")
    if uncertainty.sampling_scheme != "simple_random_with_replacement":
        raise ValueError(
            "bootstrap requires sampling_scheme='simple_random_with_replacement'"
        )
    if uncertainty.dependence != "independent":
        raise ValueError("bootstrap requires dependence='independent'")
    if uncertainty.missingness != "none":
        raise ValueError("bootstrap requires missingness='none'")
    if (
        isinstance(replicates, bool)
        or not isinstance(replicates, int)
        or not 2 <= replicates <= 2000
    ):
        raise ValueError("replicates must be an integer from 2 through 2000")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    if (
        isinstance(max_dimension, bool)
        or not isinstance(max_dimension, int)
        or max_dimension < 1
    ):
        raise ValueError("max_dimension must be a positive simplex dimension")
    if (
        isinstance(max_points, bool)
        or not isinstance(max_points, int)
        or max_points < len(rows)
    ):
        raise ValueError("max_points must be an integer at least as large as the sample size")

    from .tic import (
        compare_persistence_diagrams,
        persistent_homology,
        vietoris_rips_filtration,
    )

    def diagram(sample):
        diameter = max(
            (sqrt(fsum((a - b) ** 2 for a, b in zip(left, right)))
             for left, right in combinations(sample, 2)),
            default=0.0,
        )
        filtration = vietoris_rips_filtration(
            sample,
            max_edge_length=diameter,
            max_dimension=max_dimension,
            metric="euclidean",
            max_points=max_points,
            max_simplices=max_simplices,
            max_candidate_simplices=max_candidate_simplices,
        )
        report = persistent_homology(filtration["filtered_simplices"])
        # The top computed simplex dimension is needed to kill classes in
        # the preceding homology dimension; do not report its incomplete
        # homology as if higher-dimensional cofaces had been included.
        report["intervals"] = [
            interval for interval in report["intervals"]
            if interval["dimension"] < filtration["max_dimension"]
        ]
        return report, filtration

    reference_report, reference_filtration = diagram(rows)
    rng = random.Random(seed)
    resamples = []
    finite_distances = []
    infinite_count = 0
    for replicate in range(replicates):
        indices = [rng.randrange(len(rows)) for _ in rows]
        sample = [rows[index] for index in indices]
        replicate_report, _ = diagram(sample)
        comparison = compare_persistence_diagrams(reference_report, replicate_report)
        distance = comparison["distance"]
        if distance is None:
            infinite_count += 1
        else:
            finite_distances.append(distance)
        resamples.append({
            "replicate": replicate,
            "sample_indices": indices,
            "bottleneck_distance": distance,
            "distance_status": "infinite" if distance is None else "finite",
        })

    quantiles = None
    if finite_distances:
        quantiles = {
            "q025": _empirical_quantile(finite_distances, 0.025),
            "q50": _empirical_quantile(finite_distances, 0.50),
            "q975": _empirical_quantile(finite_distances, 0.975),
            "scope": "finite replicates only; descriptive empirical quantiles",
        }
    return {
        "analysis": "imia_rips_persistence_iid_bootstrap_v1",
        "status": "complete" if infinite_count == 0 else "contains_infinite_distances",
        "sampling_design": uncertainty.sampling_design,
        "sampling_scheme": uncertainty.sampling_scheme,
        "dependence": uncertainty.dependence,
        "missingness": uncertainty.missingness,
        "seed": seed,
        "replicate_count": replicates,
        "sample_size": len(rows),
        "metric": "euclidean",
        "filtration": "complete_edge_range_vietoris_rips",
        "max_simplex_dimension": reference_filtration["max_dimension"],
        "reported_homology_dimensions": list(range(reference_filtration["max_dimension"])),
        "reference_persistence_diagram": reference_report,
        "resamples": resamples,
        "distance_summary": {
            "finite_count": len(finite_distances),
            "infinite_count": infinite_count,
            "minimum_finite": min(finite_distances) if finite_distances else None,
            "maximum_finite": max(finite_distances) if finite_distances else None,
            "empirical_quantiles": quantiles,
        },
        "interpretation": (
            "Bootstrap sensitivity of the sampled point cloud's persistence diagram " 
            "under the declared iid simple-random sampling model. Empirical quantiles " 
            "are descriptive only, not confidence intervals or calibrated coverage."
        ),
        "not_included": [
            "coordinate measurement-error bounds",
            "clustered, spatially dependent, temporal, stratified or finite-population design effects",
            "missing-data mechanisms",
            "population-level topological truth",
        ],
        "replay": {
            "requires_original_point_cloud": True,
            "retained_resample_indices": True,
            "generator": "Python random.Random with randrange and recorded seed",
        },
        "statistical_confidence_interval": None,
        "uncertainty_reporting": {
            "schema": "imia.sampling-uncertainty-report.v1",
            "descriptive_summary": {
                "minimum_finite": min(finite_distances) if finite_distances else None,
                "maximum_finite": max(finite_distances) if finite_distances else None,
                "empirical_quantiles": quantiles,
                "finite_replicate_count": len(finite_distances),
                "infinite_replicate_count": infinite_count,
            },
            "inferential_status": "not_established",
            "confidence_interval": None,
            "coverage_evidence": None,
            "reasons": [
                "known-truth coverage and calibration have not been established",
                "empirical bootstrap quantiles describe resamples, not confidence limits",
                "infinite replicate distances are counted separately from finite summaries",
            ],
            "next_validation_gate": "W2.6 known-truth coverage and calibration evaluation",
        },
        "scientific_truth_established": False,
    }
