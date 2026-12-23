"""Bounded, domain-specific computational probes for six research campaigns.

Every engine is an explicitly limited numerical/algebraic experiment. None is
a solver or proof procedure for its associated Millennium Prize Problem.
Only the Python standard library is required.
"""
from __future__ import annotations

import cmath
import math
import random
import inspect
from fractions import Fraction
from typing import Any


def _require_int(name: str, value: Any, low: int, high: int) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low}, {high}]")
    return value


def _rank(matrix: list[list[int]]) -> int:
    """Exact rational row rank using Fraction Gaussian elimination."""
    if not matrix:
        return 0
    rows = [[Fraction(x) for x in row] for row in matrix]
    pivot_row = 0
    for col in range(len(rows[0])):
        pivot = next((r for r in range(pivot_row, len(rows)) if rows[r][col]), None)
        if pivot is None:
            continue
        rows[pivot_row], rows[pivot] = rows[pivot], rows[pivot_row]
        scale = rows[pivot_row][col]
        rows[pivot_row] = [x / scale for x in rows[pivot_row]]
        for r in range(len(rows)):
            if r != pivot_row and rows[r][col]:
                factor = rows[r][col]
                rows[r] = [a - factor * b for a, b in zip(rows[r], rows[pivot_row])]
        pivot_row += 1
        if pivot_row == len(rows):
            break
    return pivot_row


def riemann_finite_dirichlet_probe(*, cutoff: int = 400, heights: tuple[float, ...] = (14.134725, 21.022040, 25.010858)) -> dict[str, Any]:
    """Evaluate finite Dirichlet partial sums at selected critical-line heights."""
    cutoff = _require_int("cutoff", cutoff, 20, 5000)
    if not heights or any(not math.isfinite(t) or t <= 0 for t in heights):
        raise ValueError("heights must be a nonempty sequence of finite positive values")
    values = []
    for t in heights:
        s = complex(0.5, float(t))
        total = sum(cmath.exp(-s * math.log(n)) for n in range(1, cutoff + 1))
        values.append({"height": float(t), "partial_sum": [total.real, total.imag],
                       "absolute_value": abs(total)})
    return {"engine": "finite_critical_line_dirichlet_sum", "cutoff": cutoff,
            "evaluations": values,
            "interpretation": "Finite partial sums only; not zeta-zero computation or RH evidence."}


def navier_stokes_burgers_probe(*, cells: int = 64, steps: int = 120, viscosity: float = 0.08) -> dict[str, Any]:
    """Evolve a periodic 1-D viscous Burgers surrogate by conservative finite differences."""
    cells = _require_int("cells", cells, 16, 256)
    steps = _require_int("steps", steps, 1, 2000)
    if not isinstance(viscosity, (int, float)) or not math.isfinite(viscosity) or viscosity <= 0:
        raise ValueError("viscosity must be finite and positive")
    dx = 2.0 * math.pi / cells
    x = [i * dx for i in range(cells)]
    u = [math.sin(v) for v in x]
    dt = min(0.2 * dx / max(1.0, max(abs(v) for v in u)), 0.2 * dx * dx / viscosity)
    initial_mass = sum(u) * dx
    for _ in range(steps):
        flux = [0.5 * v * v for v in u]
        nxt = []
        for i in range(cells):
            left, right = (i - 1) % cells, (i + 1) % cells
            advective = -(flux[right] - flux[left]) / (2.0 * dx)
            diffusive = viscosity * (u[right] - 2.0 * u[i] + u[left]) / (dx * dx)
            nxt.append(u[i] + dt * (advective + diffusive))
        u = nxt
    final_mass = sum(u) * dx
    return {"engine": "periodic_1d_viscous_burgers_finite_difference",
            "cells": cells, "steps": steps, "viscosity": float(viscosity), "dt": dt,
            "initial_mass": initial_mass, "final_mass": final_mass,
            "mass_drift": final_mass - initial_mass, "min_value": min(u), "max_value": max(u),
            "interpretation": "1-D scalar viscous Burgers surrogate; not 3-D incompressible Navier-Stokes regularity evidence."}


def yang_mills_u1_lattice_probe(*, lattice_size: int = 8, beta: float = 1.5, seed: int = 1729) -> dict[str, Any]:
    """Compute Wilson plaquette observables for a seeded 2-D compact U(1) link field."""
    lattice_size = _require_int("lattice_size", lattice_size, 2, 32)
    seed = _require_int("seed", seed, 0, 2**32 - 1)
    if not isinstance(beta, (int, float)) or not math.isfinite(beta) or beta < 0:
        raise ValueError("beta must be finite and nonnegative")
    rng = random.Random(seed)
    link_x = [[rng.uniform(-math.pi, math.pi) for _ in range(lattice_size)] for _ in range(lattice_size)]
    link_y = [[rng.uniform(-math.pi, math.pi) for _ in range(lattice_size)] for _ in range(lattice_size)]
    plaquettes = []
    for y in range(lattice_size):
        for x in range(lattice_size):
            xp, yp = (x + 1) % lattice_size, (y + 1) % lattice_size
            angle = (link_x[y][x] + link_y[y][xp] - link_x[yp][x] - link_y[y][x])
            plaquettes.append(math.cos(angle))
    mean_plaquette = sum(plaquettes) / len(plaquettes)
    action = beta * sum(1.0 - p for p in plaquettes)
    return {"engine": "two_dimensional_compact_u1_wilson_plaquette_probe",
            "lattice_size": lattice_size, "beta": float(beta), "seed": seed,
            "plaquette_count": len(plaquettes), "mean_plaquette": mean_plaquette,
            "wilson_action": action,
            "interpretation": "Single seeded 2-D U(1) configuration; not 4-D non-Abelian Yang-Mills theory or a mass-gap proof."}


def hodge_simplicial_cochain_probe() -> dict[str, Any]:
    """Check a tiny triangle simplicial cochain complex using exact rational ranks."""
    # Oriented triangle edges (v1-v0, v2-v1, v2-v0).
    boundary_1 = [[-1, 0, -1], [1, -1, 0], [0, 1, 1]]
    boundary_2 = [[1], [1], [-1]]
    product = [[sum(boundary_1[i][k] * boundary_2[k][j] for k in range(3))
                for j in range(1)] for i in range(3)]
    rank_d1 = _rank([list(row) for row in zip(*boundary_1)])
    rank_d2 = _rank([list(row) for row in zip(*boundary_2)])
    # H^1 dimension = dim C^1 - rank(delta^0) - rank(delta^1).
    h1_dimension = 3 - rank_d1 - rank_d2
    return {"engine": "exact_rational_triangle_cochain_complex",
            "boundary_1": boundary_1, "boundary_2": boundary_2,
            "boundary_composition": product, "chain_condition": all(v == 0 for row in product for v in row),
            "rank_boundary_1": _rank(boundary_1), "rank_boundary_2": _rank(boundary_2),
            "h1_dimension": h1_dimension,
            "interpretation": "Exact computation for one finite simplicial triangle; not the Hodge conjecture for projective varieties."}


def bsd_finite_elliptic_point_count_probe(*, a: int = -1, b: int = 0, prime_limit: int = 43) -> dict[str, Any]:
    """Count points modulo small good primes on y^2 = x^3 + a*x + b."""
    a = _require_int("a", a, -20, 20)
    b = _require_int("b", b, -20, 20)
    prime_limit = _require_int("prime_limit", prime_limit, 5, 97)
    if 4 * a**3 + 27 * b**2 == 0:
        raise ValueError("singular elliptic curve: discriminant is zero")
    primes = []
    for n in range(2, prime_limit + 1):
        if all(n % d for d in range(2, math.isqrt(n) + 1)):
            p = n
            if (-16 * (4 * a**3 + 27 * b**2)) % p == 0:
                continue
            count = 1  # point at infinity
            for x in range(p):
                rhs = (x**3 + a * x + b) % p
                count += sum(1 for y in range(p) if (y * y) % p == rhs)
            primes.append({"prime": p, "point_count": count, "a_p": p + 1 - count})
    return {"engine": "elliptic_curve_finite_field_point_counts",
            "curve": {"a": a, "b": b, "equation": "y^2 = x^3 + a*x + b"},
            "prime_data": primes,
            "interpretation": "Finite-field point counts at selected good primes; not analytic continuation, rank determination, or BSD verification."}


def p_vs_np_bounded_3sat_probe(*, variables: int = 8, clauses: int = 24, seed: int = 1729) -> dict[str, Any]:
    """Exhaustively count satisfying assignments for one seeded bounded 3-CNF instance."""
    variables = _require_int("variables", variables, 2, 16)
    clauses = _require_int("clauses", clauses, 1, 200)
    seed = _require_int("seed", seed, 0, 2**32 - 1)
    rng = random.Random(seed)
    formula = []
    for _ in range(clauses):
        chosen = rng.sample(range(1, variables + 1), 3)
        formula.append([v if rng.randrange(2) else -v for v in chosen])
    satisfying = 0
    for mask in range(1 << variables):
        if all(any(((mask >> (abs(lit) - 1)) & 1) == (lit > 0) for lit in clause)
               for clause in formula):
            satisfying += 1
    return {"engine": "exhaustive_bounded_3sat",
            "variables": variables, "clauses": clauses, "seed": seed,
            "assignments_examined": 1 << variables, "satisfying_assignments": satisfying,
            "decision": "SAT" if satisfying else "UNSAT", "formula": formula,
            "interpretation": "One finite 3-CNF instance exhaustively solved; not a complexity-class separation or P-versus-NP result."}


ENGINES = {
    "riemann-hypothesis": riemann_finite_dirichlet_probe,
    "navier-stokes": navier_stokes_burgers_probe,
    "yang-mills-mass-gap": yang_mills_u1_lattice_probe,
    "hodge-conjecture": hodge_simplicial_cochain_probe,
    "birch-swinnerton-dyer": bsd_finite_elliptic_point_count_probe,
    "p-vs-np": p_vs_np_bounded_3sat_probe,
}


def run_domain_probe(problem_id: str, config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run one domain-specific bounded probe with caller-specified safe parameters."""
    if problem_id not in ENGINES:
        raise ValueError(f"unsupported campaign id: {problem_id}")
    if config is None:
        config = {}
    if not isinstance(config, dict):
        raise ValueError("config must be an object")
    engine = ENGINES[problem_id]
    effective_config = {
        name: parameter.default
        for name, parameter in inspect.signature(engine).parameters.items()
        if parameter.default is not inspect.Parameter.empty
    }
    effective_config.update(config)
    result = engine(**config)
    return {"campaign_id": problem_id, "status": "EXECUTED",
            "scope": "bounded domain-specific computational probe",
            "implementation_id": f"imia.domain_probes:{engine.__name__}",
            "configuration": effective_config,
            "scientific_discovery_claim": False, "solution_claim": False,
            "theorem_verified": False, "result": result}


def run_six_domain_probe_cycle(cycle_id: str) -> dict[str, Any]:
    """Execute all six bounded domain probes and return a digest-bound cycle record."""
    import json
    from datetime import datetime, timezone
    from hashlib import sha256
    from imia.campaign_evidence_registry import CAMPAIGN_IDS

    if not isinstance(cycle_id, str) or not cycle_id.strip():
        raise ValueError("cycle_id must be a non-empty string")
    dossiers = [run_domain_probe(problem_id) for problem_id in CAMPAIGN_IDS]
    payload = {
        "schema": "imia.six-domain-probe-cycle.v1",
        "cycle_id": cycle_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "campaigns_expected": 6,
        "campaigns_executed": len(dossiers),
        "dossiers": dossiers,
        "cross_campaign_analysis": {
            "status": "NOT_PERFORMED",
            "reason": "The six outputs have different mathematical meanings and bounded scopes; no validated cross-domain scientific relation is established."
        },
        "scientific_discovery_claim": False,
        "solution_claim": False,
        "theorem_verified": False,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    payload["cycle_digest"] = sha256(canonical.encode("utf-8")).hexdigest()
    return payload
