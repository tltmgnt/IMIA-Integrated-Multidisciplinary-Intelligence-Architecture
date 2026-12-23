"""Conservative deterministic uncertainty propagation for Euclidean TIC distances.

Bounds are valid only under the declared per-coordinate absolute-error model:
each true coordinate differs from its supplied value by no more than its
corresponding bound. This module makes no probabilistic or confidence claim.
"""
from itertools import combinations
from math import fsum, isfinite, sqrt
from typing import Sequence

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
