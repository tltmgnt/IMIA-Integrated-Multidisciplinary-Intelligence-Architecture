"""Exact bounded checks for the Jordan-quiver Nakajima variety, B0.

This module verifies rational fixtures for the one-dimensional Jordan-quiver
case. It is not a general quiver-variety constructor or a proof assistant.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import json
from typing import TypeAlias

ExactRational: TypeAlias = Fraction | int | str


def _fraction(value: ExactRational, name: str) -> Fraction:
    """Convert an explicitly exact scalar; reject floats and booleans."""
    if isinstance(value, bool) or isinstance(value, float):
        raise TypeError(f"{name} must be an exact rational (int, Fraction, or str)")
    if not isinstance(value, (int, Fraction, str)):
        raise TypeError(f"{name} must be an exact rational (int, Fraction, or str)")
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError(f"{name} is not a valid rational") from error


def _fraction_record(value: Fraction) -> dict[str, int]:
    return {"numerator": value.numerator, "denominator": value.denominator}


@dataclass(frozen=True)
class JordanQuiverB0:
    """A rational point in the framed Jordan-quiver representation space.

    V = W = Q (embedded in C); X,Y are scalar endomorphisms,
    I: W -> V and J: V -> W are scalar framing maps.
    """

    x: ExactRational
    y: ExactRational
    i: ExactRational
    j: ExactRational

    def __post_init__(self) -> None:
        for name in ("x", "y", "i", "j"):
            object.__setattr__(self, name, _fraction(getattr(self, name), name))

    @property
    def moment_map(self) -> Fraction:
        """Scalar [X,Y] + IJ for the declared one-loop convention."""
        return self.x * self.y - self.y * self.x + self.i * self.j

    @property
    def stable(self) -> bool:
        """Generated-by-framing stability for dim(V)=1."""
        return self.i != 0

    def gauge_transform(self, g: ExactRational) -> "JordanQuiverB0":
        """Apply g in GL(V)=Q*, preserving the moment-map equation."""
        scalar = _fraction(g, "g")
        if scalar == 0:
            raise ValueError("gauge scalar g must be non-zero")
        return JordanQuiverB0(
            x=self.x,
            y=self.y,
            i=scalar * self.i,
            j=self.j / scalar,
        )

    def canonical_coordinates(self) -> dict[str, object]:
        """Normalize I to 1 on the stable locus; return the C^2 coordinates."""
        if not self.stable:
            raise ValueError("canonical quotient coordinates require stability (I != 0)")
        if self.moment_map != 0:
            raise ValueError("canonical quotient coordinates require the moment-map equation")
        return {
            "x": _fraction_record(self.x),
            "y": _fraction_record(self.y),
            "normalized_i": _fraction_record(Fraction(1)),
            "normalized_j": _fraction_record(Fraction(0)),
            "normalizing_gauge_scalar": _fraction_record(1 / self.i),
        }


def run_jordan_quiver_b0(problem: JordanQuiverB0) -> dict[str, object]:
    """Run finite exact checks and return an auditable, non-proof result."""
    moment_map_ok = problem.moment_map == 0
    stability_ok = problem.stable
    accepted = moment_map_ok and stability_ok
    result: dict[str, object] = {
        "schema": "imia.quiver-variety.jordan-b0.v1",
        "benchmark_id": "QV-JORDAN-B0",
        "input": {
            name: _fraction_record(getattr(problem, name))
            for name in ("x", "y", "i", "j")
        },
        "convention": {
            "quiver": "one vertex, one loop (Jordan quiver)",
            "dimension_vectors": {"v": [1], "w": [1]},
            "doubled_loop_maps": "X,Y in End(V)",
            "moment_map": "[X,Y] + I*J = 0",
            "stability": "the smallest invariant subspace containing Im(I) is V",
            "base_field_for_executable_fixtures": "Q embedded in C",
        },
        "checks": {
            "exact_rational_inputs": True,
            "moment_map_zero": moment_map_ok,
            "moment_map_value": _fraction_record(problem.moment_map),
            "generated_by_framing_stability": stability_ok,
            "gauge_action_defined": True,
        },
        "claim_state": "COMPUTATIONALLY_SUPPORTED" if accepted else "REJECTED",
        "proof_status": "NOT_A_GENERAL_MATHEMATICAL_PROOF",
        "scope_limit": (
            "Exact checks apply to this rational fixture in the dim(V)=dim(W)=1 "
            "Jordan-quiver case; they do not construct or prove properties of "
            "general Nakajima quiver varieties."
        ),
    }
    if accepted:
        result["quotient_coordinates"] = problem.canonical_coordinates()
        result["bounded_conclusion"] = (
            "The accepted fixture reduces to its exact (x,y) coordinates; "
            "the general n=1 Jordan-quiver quotient identification with C^2 "
            "is supplied by the mathematical derivation, not inferred from sampling."
        )
    canonical = json.dumps(
        result, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    result["artifact_sha256"] = sha256(canonical).hexdigest()
    return result
