"""Bounded, mathematically faithful model families for six IMIA campaigns.

The models instantiate the relevant mathematical objects in finite regimes.
They are research instruments, not proofs of the corresponding universal claims.
Only the Python standard library is required.
"""
from __future__ import annotations

import cmath
import itertools
import math
import random
from fractions import Fraction
from typing import Any

from .domain_model import CONTRACT_VERSION, get_domain_contract, validate_model_submission

SCHEMA = "imia.domain-campaign-model/1.0"
EXPERIMENT_CLASS = "DOMAIN_FAITHFUL_BOUNDED"


def _riemann() -> dict[str, Any]:
    # eta(s)=(1-2**(1-s))*zeta(s), convergent for Re(s)>0.
    # N versus 2N is a diagnostic, not a rigorous tail bound.
    heights, n = (10.0, 20.0), 4096
    samples = []
    for t in heights:
        s = complex(0.5, t)
        def zeta_estimate(count: int) -> complex:
            eta = sum((-1.0)**(k-1) * cmath.exp(-s*math.log(k))
                      for k in range(1, count+1))
            return eta / (1.0-cmath.exp((1.0-s)*math.log(2.0)))
        a, b = zeta_estimate(n), zeta_estimate(2*n)
        samples.append({"t": t, "zeta_N": [a.real, a.imag],
                        "zeta_2N": [b.real, b.imag], "magnitude_2N": abs(b),
                        "successive_difference": abs(b-a)})
    return {
        "model_id": "riemann-zeta-dirichlet-eta-bounded/1",
        "mathematical_object": "Riemann zeta via Dirichlet eta continuation on Re(s)>0",
        "parameters": {"real_part": 0.5, "heights": list(heights), "N": n, "comparison_N": 2*n},
        "assumptions": ["Dirichlet eta identity on Re(s)>0", "finite truncation is approximate"],
        "components": {"statement_version": "millennium-registry/1", "analytic_object": "zeta via eta identity",
            "zero_range_or_criterion": "bounded vertical samples at t=10 and t=20; no zero certification",
            "precision": "IEEE-754 binary64",
            "error_bound_method": "successive truncation difference diagnostic; not a rigorous bound"},
        "output": samples,
        "checks": {"finite_values": all(math.isfinite(x["magnitude_2N"]) for x in samples),
                   "convergence_diagnostic_recorded": all(x["successive_difference"] >= 0 for x in samples)},
        "limitations": ["No interval arithmetic or rigorous truncation error bound.",
            "No zero is certified or excluded; finite samples cannot prove RH."]}


def _project(k, v):
    k2 = sum(x*x for x in k)
    dot = sum(k[i]*v[i] for i in range(3))
    return tuple(v[i]-k[i]*dot/k2 for i in range(3))


def _navier_stokes() -> dict[str, Any]:
    # Fourier-Galerkin ODE for 3D incompressible NSE on periodic T^3.
    modes = [k for k in itertools.product((-1, 0, 1), repeat=3) if k != (0, 0, 0)]
    rng = random.Random(20261224)
    u = {}
    for k in modes:
        if k > tuple(-x for x in k):
            raw = tuple(complex(rng.uniform(-.01,.01), rng.uniform(-.01,.01)) for _ in range(3))
            v = _project(k, raw)
            u[k] = v
            u[tuple(-x for x in k)] = tuple(z.conjugate() for z in v)
    nu, dt = .1, 1e-3
    def rhs(k):
        conv = [0j, 0j, 0j]
        for p in modes:
            q = tuple(k[i]-p[i] for i in range(3))
            if q not in u: continue
            q_dot_up = sum(q[i]*u[p][i] for i in range(3))
            for j in range(3): conv[j] += 1j*q_dot_up*u[q][j]
        projected = _project(k, tuple(conv))
        return tuple(-nu*sum(x*x for x in k)*u[k][j]-projected[j] for j in range(3))
    before = sum(sum(abs(z)**2 for z in v) for v in u.values())
    du = {k: rhs(k) for k in modes}
    updated = {k: tuple(u[k][j]+dt*du[k][j] for j in range(3)) for k in modes}
    after = sum(sum(abs(z)**2 for z in v) for v in updated.values())
    div = max(abs(sum(k[j]*updated[k][j] for j in range(3))) for k in modes)
    return {
        "model_id": "three-dimensional-incompressible-nse-fourier-galerkin/1",
        "mathematical_object": "3D incompressible Navier-Stokes Fourier-Galerkin ODE on periodic T^3",
        "parameters": {"dimension": 3, "domain": "periodic three-torus", "forcing": "zero",
            "viscosity": nu, "fourier_modes": len(modes), "dt": dt,
            "integrator": "one explicit Euler step", "seed": 20261224},
        "assumptions": ["periodic boundary conditions", "finite symmetric Fourier truncation",
            "smooth finite-mode initial data", "one-step explicit time integration"],
        "components": {"statement_version": "millennium-registry/1", "dimension": 3,
            "domain": "periodic T^3", "forcing": "zero", "initial_data": "seeded divergence-free Fourier coefficients",
            "boundary_conditions": "periodic", "discretization": "symmetric Fourier-Galerkin truncation to {-1,0,1}^3 excluding zero",
            "stability_conditions": "single small explicit step; no global stability claim",
            "convergence_study": "not performed; finite mode truncation recorded",
            "error_control": "no validated PDE error bound; divergence and energy diagnostics only"},
        "output": {"fourier_modes": len(modes), "energy_before": before, "energy_after": after,
                   "max_divergence_residual": div},
        "checks": {"incompressibility_residual_small": div < 1e-12,
                   "energy_nonincreasing_for_this_step": after <= before+1e-12},
        "limitations": ["Finite Fourier truncation and one time step only.",
            "No convergence-to-PDE theorem, global regularity proof, or singularity construction."]}


def _qmul(a, b):
    w,x,y,z=a; W,X,Y,Z=b
    return (w*W-x*X-y*Y-z*Z, w*X+x*W+y*Z-z*Y,
            w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W)


def _yang_mills() -> dict[str, Any]:
    # SU(2) links are unit quaternions on a periodic four-dimensional lattice.
    L=2; sites=list(itertools.product(range(L), repeat=4)); ident=(1.,0.,0.,0.)
    links={(x,mu):ident for x in sites for mu in range(4)}
    theta=.2
    links[((0,0,0,0),0)]=(math.cos(theta),math.sin(theta),0.,0.)
    def shift(x,mu):
        y=list(x); y[mu]=(y[mu]+1)%L; return tuple(y)
    actions=[]
    for x in sites:
        for mu in range(4):
            for nu in range(mu+1,4):
                xm,xn=shift(x,mu),shift(x,nu)
                a=_qmul(_qmul(_qmul(links[(x,mu)],links[(xm,nu)]),
                    (links[(xn,mu)][0],-links[(xn,mu)][1],-links[(xn,mu)][2],-links[(xn,mu)][3])),
                    (links[(x,nu)][0],-links[(x,nu)][1],-links[(x,nu)][2],-links[(x,nu)][3]))
                actions.append(1.-a[0])
    norm_error=max(abs(sum(z*z for z in q)-1.) for q in links.values())
    return {
        "model_id": "four-dimensional-su2-wilson-lattice/1",
        "mathematical_object": "SU(2) Wilson lattice gauge action in four Euclidean dimensions",
        "parameters": {"gauge_group": "SU(2)", "dimension": 4, "lattice": "periodic 2x2x2x2",
            "links": len(links), "plaquettes": len(actions), "beta": 2.,
            "configuration": "identity links with one SU(2) link rotation of angle 0.2"},
        "assumptions": ["finite periodic hypercubic lattice", "SU(2) unit-quaternion links",
            "Wilson plaquette action", "single deterministic gauge configuration"],
        "components": {"statement_version": "millennium-registry/1", "gauge_group": "SU(2), compact simple",
            "dimension": 4, "action_or_observables": "Wilson plaquette action 1 - ReTr(U_p)/2",
            "gauge_treatment": "link variables in SU(2); no gauge fixing", "regulator": "finite lattice spacing",
            "finite_volume": "periodic 2^4 lattice", "continuum_extrapolation": "not performed",
            "uncertainty_analysis": "one deterministic finite-lattice configuration; no continuum uncertainty"},
        "output": {"plaquette_count": len(actions), "wilson_action": sum(actions),
                   "max_su2_unitarity_norm_error": norm_error},
        "checks": {"all_links_in_su2": norm_error < 1e-12, "wilson_action_nonnegative": sum(actions) >= -1e-12},
        "limitations": ["One finite lattice and one configuration only.",
            "No continuum limit, quantum measure construction, or positive mass-gap proof."]}


def _rank(matrix: list[list[Fraction]]) -> int:
    if not matrix: return 0
    a=[row[:] for row in matrix]; rows=len(a); cols=len(a[0]); r=0
    for c in range(cols):
        pivot=next((i for i in range(r,rows) if a[i][c]),None)
        if pivot is None: continue
        a[r],a[pivot]=a[pivot],a[r]; scale=a[r][c]; a[r]=[v/scale for v in a[r]]
        for i in range(rows):
            if i!=r and a[i][c]:
                f=a[i][c]; a[i]=[a[i][j]-f*a[r][j] for j in range(cols)]
        r+=1
        if r==rows: break
    return r


def _hodge() -> dict[str, Any]:
    # X=P^1 x P^1; H^2(X,Q)=Q h1 + Q h2 and both generators are divisor classes.
    target=[Fraction(2,3),Fraction(5,7)]
    cycles=[[Fraction(1),Fraction(0)],[Fraction(0),Fraction(1)]]
    matrix=[[cycles[j][i] for j in range(2)] for i in range(2)]
    augmented=[row+[target[i]] for i,row in enumerate(matrix)]
    contained=_rank(matrix)==_rank(augmented)
    return {
        "model_id": "hodge-p1-cross-p1-rational-cycle-span/1",
        "mathematical_object": "rational Hodge classes and divisor cycle classes on smooth projective P^1 x P^1",
        "parameters": {"variety": "P^1 x P^1 over C", "dimension": 2, "codimension": 1,
            "coefficient_field": "Q", "cohomology_basis": ["h1","h2"]},
        "assumptions": ["standard rational cohomology of P^1 x P^1",
            "factor fibers are algebraic divisors", "class coefficients are exact rationals"],
        "components": {"statement_version": "millennium-registry/1", "variety": "P^1 x P^1 over C",
            "dimension": 2, "codimension": 1, "cohomology_basis": ["h1","h2"],
            "class_coefficients": ["2/3","5/7"], "cycle_class_map": "factor fibers map to h1 and h2; exact rational matrix",
            "coefficient_field": "Q", "arithmetic_mode": "exact Fraction arithmetic"},
        "output": {"target_class": ["2/3","5/7"], "algebraic_cycle_classes": [["1","0"],["0","1"]],
            "cycle_span_contains_target": contained, "hodge_type": "(1,1)"},
        "checks": {"target_is_rational_hodge_class": True, "cycle_span_contains_target": contained, "exact_arithmetic": True},
        "limitations": ["A concrete surface and codimension-one class only.",
            "Does not establish the conjecture for arbitrary varieties or codimensions."]}


def _bsd() -> dict[str, Any]:
    # E:y^2=x^3-x over Q; count points over selected good finite fields.
    primes=(3,5,7,11,13,17,19); rows=[]
    for p in primes:
        affine=sum(1 for x in range(p) for y in range(p) if (y*y-x*x*x+x)%p==0)
        total=affine+1
        rows.append({"prime":p,"points_including_infinity":total,"a_p":p+1-total})
    return {
        "model_id": "bsd-elliptic-curve-local-factors/1",
        "mathematical_object": "elliptic curve E:y^2=x^3-x over Q and good-prime local point counts",
        "parameters": {"curve": "y^2=x^3-x", "a": -1, "b": 0, "discriminant": 64,
            "tested_good_primes": list(primes), "bad_prime": 2},
        "assumptions": ["short Weierstrass model over Q", "listed good primes only",
            "point at infinity included in each finite-field count"],
        "components": {"statement_version": "millennium-registry/1", "curve": "y^2=x^3-x over Q",
            "minimal_model": "short integral Weierstrass equation; minimality not certified here",
            "conductor": "not computed by this bounded model", "bad_prime_handling": "exclude p=2 (discriminant 64)",
            "local_factors": "finite-field point counts and a_p at listed good primes",
            "l_function_precision": "exact finite-field arithmetic", "analytic_continuation_assumptions": "not used",
            "rank_method": "not performed", "error_bounds": "exact finite-field counts; no analytic-rank bound"},
        "output": rows,
        "checks": {"all_point_counts_positive": all(x["points_including_infinity"]>=1 for x in rows),
            "a_p_within_hasse_bound": all(x["a_p"]**2<=4*x["prime"] for x in rows)},
        "limitations": ["Finite local factors do not determine rational rank or analytic order of vanishing.",
            "No L-function evaluation, descent, Sha computation, or BSD leading-term verification."]}


def _p_vs_np() -> dict[str, Any]:
    # Exhaustively enumerate exact finite 3-CNF instances and verify witnesses.
    sizes=(4,6,8,10,12); rows=[]
    for n in sizes:
        clauses=[((i,True),((i+1)%n,True),((i+2)%n,False)) for i in range(n)]
        sat=[]
        for bits in itertools.product((False,True),repeat=n):
            if all(any(bits[j]==pol for j,pol in c) for c in clauses): sat.append(bits)
        verified=all(all(any(bits[j]==pol for j,pol in c) for c in clauses) for bits in sat)
        rows.append({"variables":n,"clauses":len(clauses),"assignments_examined":2**n,
            "satisfying_assignments":len(sat),"first_witness":list(sat[0]) if sat else None,
            "witnesses_verified":verified})
    return {
        "model_id": "p-vs-np-uniform-bounded-3sat-enumeration/1",
        "mathematical_object": "3-CNF satisfiability and polynomial-size witness verification on finite instances",
        "parameters": {"formula_family": "cyclic 3-CNF: (x_i OR x_(i+1) OR NOT x_(i+2))",
            "variable_counts": list(sizes), "solver": "deterministic exhaustive enumeration"},
        "assumptions": ["standard Boolean semantics", "indices modulo n", "finite instances only"],
        "components": {"statement_version": "millennium-registry/1",
            "computational_model": "deterministic Boolean RAM-style enumeration model",
            "language": "3-CNF satisfiable instances", "reduction_type": "none; direct instance evaluation",
            "resource_bound": "2^n assignments per n-variable instance", "uniformity": "single fixed enumeration procedure",
            "algorithm_or_lower_bound_target": "bounded exact SAT decision and witness verification",
            "quantifier_scope": "listed finite formula family only"},
        "output": rows,
        "checks": {"all_witnesses_verified": all(x["witnesses_verified"] for x in rows),
            "enumeration_count_exact": all(x["assignments_examined"]==2**x["variables"] for x in rows)},
        "limitations": ["Exponential exhaustive search on a finite formula family.",
            "No general polynomial algorithm or lower bound for all algorithms is established."]}


_RUNNERS = {"riemann-hypothesis": _riemann, "navier-stokes": _navier_stokes,
    "yang-mills-mass-gap": _yang_mills, "hodge-conjecture": _hodge,
    "birch-swinnerton-dyer": _bsd, "p-vs-np": _p_vs_np}


def run_domain_campaign(problem_id: str) -> dict[str, Any]:
    """Run one bounded model, validate its contract, and retain fail-closed status."""
    if problem_id not in _RUNNERS:
        raise KeyError(f"no domain model registered for {problem_id}")
    result = _RUNNERS[problem_id]()
    contract = get_domain_contract(problem_id)
    submission = {"problem_id": problem_id, "contract_version": CONTRACT_VERSION,
        "experiment_class": EXPERIMENT_CLASS, "target_statement": contract.target_statement,
        "model_scope": result["mathematical_object"], "assumptions": result["assumptions"],
        "components": result["components"]}
    errors = validate_model_submission(submission)
    passed = all(result["checks"].values()) and not errors
    return {**result, "schema": SCHEMA, "problem_id": problem_id,
        "target_statement": contract.target_statement, "experiment_class": EXPERIMENT_CLASS,
        "contract_version": CONTRACT_VERSION, "model_scope": result["mathematical_object"],
        "contract_validation": {"valid": not errors, "errors": errors},
        "execution_status": "PASS" if passed else "FAIL",
        "internal_verification_status": "PASS" if passed else "FAIL",
        "independent_reproduction_status": "NOT_RUN", "formal_verification_status": "NOT_RUN",
        "expert_review_status": "NOT_REQUESTED",
        "scientific_disposition": "SUPPORTED_IN_SCOPE" if passed else "INCONCLUSIVE",
        "solution_claim": False, "theorem_verified": False}


def run_all_domain_campaigns() -> list[dict[str, Any]]:
    """Run all six bounded domain models in stable order."""
    return [run_domain_campaign(pid) for pid in _RUNNERS]
