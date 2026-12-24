"""Content-addressed receipts for finite-resolution campaign diagnostics."""
from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from .reference_verification import sha256_json
from .numerical_evidence import refinement_diagnostics

REFINEMENT_RECEIPT_SCHEMA = "imia.refinement-evidence/1.0"


def create_refinement_evidence(
    *,
    problem_id: str,
    method_id: str,
    metric_name: str,
    resolution_labels: Sequence[str],
    metric_values: Sequence[float],
    input_snapshots: Sequence[Any],
    output_snapshots: Sequence[Any],
) -> dict[str, Any]:
    """Hash actual frozen inputs and outputs alongside a diagnostic series.

    Each list position must describe the same execution/resolution. This
    receipt records provenance and observed differences only; it never
    certifies convergence or supplies a numerical error bound.
    """
    for name, value in (("problem_id", problem_id), ("method_id", method_id),
                        ("metric_name", metric_name)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
    lengths = {len(resolution_labels), len(metric_values),
               len(input_snapshots), len(output_snapshots)}
    if len(lengths) != 1:
        raise ValueError("labels, metrics, inputs, and outputs must have equal lengths")
    if len(resolution_labels) < 2:
        raise ValueError("at least two resolutions are required")
    labels = list(resolution_labels)
    if any(not isinstance(label, str) or not label.strip() for label in labels):
        raise ValueError("every resolution label must be a non-empty string")
    if len(set(labels)) != len(labels):
        raise ValueError("resolution labels must be unique")
    values = [float(value) for value in metric_values]
    if not all(math.isfinite(value) for value in values):
        raise ValueError("metric values must all be finite")

    executions = []
    for label, value, inputs, outputs in zip(
        labels, values, input_snapshots, output_snapshots
    ):
        executions.append({
            "resolution": label,
            "metric_value": value,
            "inputs_sha256": sha256_json(inputs),
            "outputs_sha256": sha256_json(outputs),
        })
    diagnostics = refinement_diagnostics(values)
    return {
        "schema": REFINEMENT_RECEIPT_SCHEMA,
        "problem_id": problem_id,
        "method_id": method_id,
        "metric_name": metric_name,
        "executions": executions,
        "diagnostics": diagnostics,
        "evidence_class": "FINITE_RESOLUTION_DIAGNOSTIC",
        "convergence_claim": False,
        "error_bound": None,
        "claim_promotion": False,
        "limitations": [
            "Hashes bind the recorded JSON snapshots; they do not authenticate who produced them.",
            "Different resolution labels do not prove a consistent or convergent numerical scheme.",
            "Finite differences and ratios are diagnostics, not rigorous error estimates.",
            "No PDE convergence, analytic convergence, or theorem-level conclusion is certified.",
        ],
    }
