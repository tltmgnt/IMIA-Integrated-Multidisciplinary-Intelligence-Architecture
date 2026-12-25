"""Fail-closed differential assurance for finite Vietoris-Rips persistence.

IMIA's boundary-matrix implementation is compared with GUDHI on the same
finite Euclidean point cloud, edge threshold, homology field and truncation.
Agreement is computational corroboration, not a theorem or data-validity claim.
"""
from __future__ import annotations

import json
from hashlib import sha256
from math import inf, isclose, isfinite, isinf
from typing import Any

from imia.mathematical_assurance import assess_mathematical_claim
from imia.tic import persistent_homology, vietoris_rips_filtration


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


def _positive_intervals(intervals: list[tuple[int, float, float | None]]) -> list:
    """Drop zero bars, which can vary with tie ordering across implementations."""
    return sorted(
        [
            item for item in intervals
            if item[2] is None or item[2] - item[1] > 1e-9
        ],
        key=lambda item: (
            item[0], item[1], inf if item[2] is None else item[2]
        ),
    )


def _normalize_ours(report: dict[str, Any]) -> list[tuple[int, float, float | None]]:
    result = []
    for item in report["intervals"]:
        death = item["death"]
        result.append((
            int(item["dimension"]),
            float(item["birth"]),
            None if death is None else float(death),
        ))
    return _positive_intervals(result)


def _normalize_gudhi(diagram: list[tuple[int, tuple[float, float]]]) -> list:
    return _positive_intervals([
        (int(dimension), float(birth), None if isinf(float(death)) else float(death))
        for dimension, (birth, death) in diagram
    ])


def _same_intervals(left: list, right: list, tolerance: float) -> bool:
    if len(left) != len(right):
        return False
    for actual, expected in zip(left, right):
        if actual[0] != expected[0]:
            return False
        if not isclose(actual[1], expected[1], rel_tol=0.0, abs_tol=tolerance):
            return False
        if actual[2] is None or expected[2] is None:
            if actual[2] is not expected[2]:
                return False
        elif not isclose(actual[2], expected[2], rel_tol=0.0, abs_tol=tolerance):
            return False
    return True


def assess_vietoris_rips_persistence(
    points: list[list[float]] | tuple[tuple[float, ...], ...],
    *,
    max_edge_length: float,
    max_dimension: int | None = 2,
    tolerance: float = 1e-9,
    max_points: int | None = 32,
    max_simplices: int | None = 10000,
    max_pairwise_distances: int | None = 10000,
    max_candidate_simplices: int | None = 1000000,
) -> dict[str, Any]:
    """Differentially assess a bounded Euclidean Rips computation using GUDHI.

    The top homological dimension of a truncated complex is excluded from
    persistence comparison because it has no available killing cofaces.
    Filtration simplex sets and birth values are compared in full.
    """
    if not isinstance(tolerance, (int, float)) or isinstance(tolerance, bool):
        raise TypeError("tolerance must be a finite positive number")
    if not isfinite(float(tolerance)) or tolerance <= 0:
        raise ValueError("tolerance must be a finite positive number")

    ours = vietoris_rips_filtration(
        points,
        max_edge_length=max_edge_length,
        max_dimension=max_dimension,
        metric="euclidean",
        max_points=max_points,
        max_simplices=max_simplices,
        max_pairwise_distances=max_pairwise_distances,
        max_candidate_simplices=max_candidate_simplices,
    )
    if ours["point_count"] == 0:
        raise ValueError("point cloud must contain at least one point")

    try:
        import gudhi
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise RuntimeError(
            "GUDHI is required for independent persistence comparison; "
            "install the topology-test extra"
        ) from exc

    effective_max_dimension = (
        ours["point_count"] - 1 if max_dimension is None
        else min(max_dimension, ours["point_count"] - 1)
    )
    reference_tree = gudhi.RipsComplex(
        points=[list(map(float, point)) for point in points],
        max_edge_length=float(max_edge_length),
    ).create_simplex_tree(max_dimension=effective_max_dimension)

    ours_filtration = {
        tuple(sorted(int(vertex) for vertex in simplex)): float(value)
        for simplex, value in ours["filtered_simplices"]
    }
    gudhi_filtration = {
        tuple(sorted(int(vertex) for vertex in simplex)): float(value)
        for simplex, value in reference_tree.get_filtration()
    }
    filtration_match = ours_filtration.keys() == gudhi_filtration.keys()
    if filtration_match:
        filtration_match = all(
            isclose(ours_filtration[simplex], gudhi_filtration[simplex],
                    rel_tol=0.0, abs_tol=tolerance)
            for simplex in ours_filtration
        )

    ours_persistence = _normalize_ours(
        persistent_homology(ours["filtered_simplices"])
    )
    gudhi_persistence = _normalize_gudhi(
        reference_tree.persistence(
            homology_coeff_field=2,
            min_persistence=1e-9,
        )
    )
    realized_dimension = max(
        len(simplex) - 1 for simplex, _ in ours["filtered_simplices"]
    )
    # A dimension-truncated complex has no cofaces to kill its top classes.
    ours_comparable = [
        interval for interval in ours_persistence
        if interval[0] < realized_dimension
    ]
    gudhi_comparable = [
        interval for interval in gudhi_persistence
        if interval[0] < realized_dimension
    ]
    persistence_match = _same_intervals(
        ours_comparable, gudhi_comparable, float(tolerance)
    )
    independent_match = filtration_match and persistence_match

    evidence = {
        "implementation": "IMIA finite boundary-matrix reduction",
        "reference": "GUDHI RipsComplex/SimplexTree",
        "gudhi_version": gudhi.__version__,
        "homology_field": "GF(2)",
        "metric": "euclidean",
        "max_edge_length": float(max_edge_length),
        "requested_max_dimension": max_dimension,
        "realized_max_dimension": realized_dimension,
        "tolerance": float(tolerance),
        "filtration_match": filtration_match,
        "persistence_match": persistence_match,
        "imia_simplex_count": len(ours_filtration),
        "gudhi_simplex_count": len(gudhi_filtration),
        "imia_comparable_bar_count": len(ours_comparable),
        "gudhi_comparable_bar_count": len(gudhi_comparable),
        "imia_persistence": ours_comparable,
        "gudhi_persistence": gudhi_comparable,
        "independent_match": independent_match,
    }
    evidence_sha256 = _digest(evidence)
    input_payload = {
        "points": [list(map(float, point)) for point in points],
        "max_edge_length": float(max_edge_length),
        "max_dimension": max_dimension,
        "metric": "euclidean",
        "homology_field": "GF(2)",
        "tolerance": float(tolerance),
        "resource_limits": ours["resource_limits"],
    }
    artifact_sha256 = _digest({"input": input_payload, "evidence": evidence})
    dossier = {
        "schema": "imia.mathematical-claim/1.0",
        "claim_id": f"vietoris-rips-persistence:{artifact_sha256}",
        "claim_type": "COMPUTATIONAL_OBSERVATION",
        "statement": (
            "IMIA's finite Euclidean Vietoris-Rips filtration and comparable "
            "positive persistence intervals agree with GUDHI within the declared tolerance."
        ),
        "domain": (
            f"Finite point cloud in R^{len(points[0])}; "
            f"edge threshold {float(max_edge_length)}; GF(2); "
            f"simplex dimension <= {effective_max_dimension}."
        ),
        "assumptions": [
            "The supplied point coordinates and their ordering are the intended input.",
            "Both implementations use Euclidean distance and the same finite edge threshold.",
            "Both implementations use homology over GF(2).",
            "Only persistence dimensions with possible killing cofaces are compared.",
            "Floating-point agreement is evaluated using the declared absolute tolerance.",
        ],
        "derivation": {
            "method": "IMIA finite clique enumeration and boundary reduction cross-checked with GUDHI",
            "artifact_sha256": artifact_sha256,
        },
        "proof_obligations": [{
            "id": "FINITE_FILTRATION_AND_PERSISTENCE_AGREEMENT",
            "description": "The finite filtration and comparable positive bars must agree with GUDHI.",
            "status": "DISCHARGED" if independent_match else "OPEN",
        }],
        "counterexample_search": {
            "method": "Full finite simplex-filtration and positive-bar differential comparison",
            "scope": (
                f"{len(ours_filtration)} simplices in the supplied point cloud, "
                "edge threshold and dimension truncation."
            ),
            "status": (
                "NO_COUNTEREXAMPLE_FOUND_WITHIN_SCOPE"
                if independent_match else "COUNTEREXAMPLE_FOUND"
            ),
        },
        "independent_check": {
            "method": f"GUDHI {gudhi.__version__} RipsComplex/SimplexTree over GF(2)",
            "status": "PASSED" if independent_match else "FAILED",
            "artifact_sha256": evidence_sha256,
        },
        "validation": {
            "software_tests": "NOT_PERFORMED",
            "mathematical_review": "NOT_PERFORMED",
            "formal_proof": "NOT_APPLICABLE",
        },
        "provenance": [{
            "kind": "input_and_output_fingerprint",
            "reference": artifact_sha256,
        }, {
            "kind": "independent_topology_reference",
            "reference": f"GUDHI {gudhi.__version__}; evidence SHA-256 {evidence_sha256}",
        }],
        "limitations": [
            "This is a finite, resource-bounded Euclidean Vietoris-Rips computation.",
            "The comparison uses floating-point coordinates and a declared absolute tolerance.",
            "The highest realized homological dimension is excluded from persistence comparison.",
            "No claim is made about untruncated, infinite, or unobserved point clouds.",
            "GUDHI agreement is differential computational evidence, not a formal proof.",
            "Input sampling, measurement error, calibration and scientific interpretation are not validated.",
            "The adapter does not mutate TECT state or assert scientific truth.",
        ],
        "class_evidence": {
            "protocol_sha256": _digest({
                "method": "finite Euclidean Vietoris-Rips plus GF(2) persistence",
                "max_dimension": max_dimension,
                "max_edge_length": float(max_edge_length),
                "tolerance": float(tolerance),
                "resource_limits": ours["resource_limits"],
            }),
            "input_sha256": _digest(input_payload),
            "output_sha256": artifact_sha256,
            "execution_reproducible": False,
        },
    }
    assessment = assess_mathematical_claim(dossier)
    return {
        "schema": "imia.topological-assurance/1.0",
        "independent_match": independent_match,
        "filtration_match": filtration_match,
        "persistence_match": persistence_match,
        "evidence": evidence,
        "evidence_sha256": evidence_sha256,
        "mathematical_assurance": assessment,
        "claim_dossier": dossier,
        "limitations": dossier["limitations"],
        "imia_filtration": ours,
    }
