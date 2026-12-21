"""Structured research registry for the six non-Poincare Millennium problems.

This module organizes investigations; it does not claim or certify solutions.
Problem status must be checked against the Clay Mathematics Institute before
each research campaign because public proof claims can change over time.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class MillenniumProblem:
    id: str
    title: str
    field: str
    target: str
    core_obligations: tuple[str, ...]
    computational_support: tuple[str, ...]
    formal_verification_boundary: str
    acceptance_criteria: tuple[str, ...]
    status_policy: str = "revalidate_with_clay_before_campaign"

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id, "title": self.title, "field": self.field,
            "target": self.target,
            "core_obligations": list(self.core_obligations),
            "computational_support": list(self.computational_support),
            "formal_verification_boundary": self.formal_verification_boundary,
            "acceptance_criteria": list(self.acceptance_criteria),
            "status_policy": self.status_policy,
        }


_COMMON_ACCEPTANCE = (
    "State all definitions, hypotheses, and quantifiers explicitly.",
    "Separate established theorems, assumptions, conjectures, and computed observations.",
    "Provide a complete proof whose dependencies are identified.",
    "Check the proof in an appropriate trusted formal system where feasible.",
    "Obtain independent expert scrutiny and reproducibility.",
    "Do not label a result a Millennium solution or prize-eligible without Clay's criteria.",
)

PROBLEMS: tuple[MillenniumProblem, ...] = (
    MillenniumProblem(
        "riemann-hypothesis", "Riemann Hypothesis", "analytic number theory",
        "Prove every nontrivial zero rho of the analytically continued Riemann zeta function has Re(rho) = 1/2.",
        ("Specify analytic continuation and functional equation.", "Control all nontrivial zeros, not only a finite computed range.", "Bridge computational evidence to a uniform theorem."),
        ("High-precision zero computations for exploration.", "Interval-arithmetic checks with explicit error bounds.", "Symbolic exploration of equivalent criteria and explicit formulas."),
        "Formalize definitions and lemmas; finite zero checks cannot establish the universal statement.",
        _COMMON_ACCEPTANCE),
    MillenniumProblem(
        "navier-stokes", "Navier–Stokes Existence and Smoothness", "nonlinear partial differential equations",
        "Resolve the Clay formulation for three-dimensional incompressible Navier–Stokes on the specified domain and data class.",
        ("Freeze the exact domain, forcing, and initial-data class.", "Track energy inequalities and regularity assumptions without circularity.", "Prove global regularity or construct a qualifying finite-time singularity."),
        ("Numerical PDE experiments for conjecture generation only.", "Validated numerics and rigorous a posteriori bounds where applicable.", "Scaling, blow-up scenario, and stability analysis."),
        "Numerical simulations alone cannot prove global regularity or singularity.",
        _COMMON_ACCEPTANCE),
    MillenniumProblem(
        "yang-mills-mass-gap", "Yang–Mills Existence and Mass Gap", "mathematical physics",
        "Construct a nontrivial four-dimensional quantum Yang–Mills theory for a compact simple gauge group and prove a strictly positive mass gap.",
        ("Specify gauge group, observables, axioms, and continuum construction.", "Establish existence and nontriviality.", "Derive a positive spectral gap with rigorous control of limits."),
        ("Lattice gauge calculations as exploratory evidence.", "Renormalization and scaling experiments with finite-size limitations.", "Symbolic checks of identities and candidate bounds."),
        "Discretized or perturbative evidence does not establish the continuum theory.",
        _COMMON_ACCEPTANCE),
    MillenniumProblem(
        "hodge-conjecture", "Hodge Conjecture", "algebraic geometry",
        "For a smooth projective complex variety, prove every rational cohomology class of type (p,p) is a rational linear combination of algebraic cycle classes of codimension p.",
        ("Make smoothness, projectivity, coefficients, and codimension explicit.", "Distinguish rational Hodge classes from integral variants.", "Construct cycles or prove the required span statement."),
        ("Exact computations in cohomology rings for bounded examples.", "Computer algebra exploration of cycle classes and intersection pairings.", "Search for counterexamples to stronger variants."),
        "Examples and dimension-specific results do not prove the general conjecture.",
        _COMMON_ACCEPTANCE),
    MillenniumProblem(
        "birch-swinnerton-dyer", "Birch and Swinnerton-Dyer Conjecture", "arithmetic geometry",
        "Relate elliptic-curve rank over Q to the order of vanishing at s=1 of its Hasse–Weil L-function, including the full leading-term formula.",
        ("Separate rank-equals-analytic-rank from the leading-coefficient formula.", "State exact hypotheses and arithmetic invariants.", "Prove the full leading-term expression."),
        ("Elliptic-curve arithmetic and descent computations.", "Certified high-precision L-function evaluation.", "Bounded conductor/rank exploration, not universal proof."),
        "Finite curve databases cannot establish the universal statement.",
        _COMMON_ACCEPTANCE),
    MillenniumProblem(
        "p-vs-np", "P versus NP", "computational complexity theory",
        "Determine whether P = NP in the standard deterministic polynomial-time model.",
        ("Fix machine model and polynomial-time reductions.", "For equality, give a uniform polynomial-time algorithm for every NP language.", "For separation, prove a lower bound for all polynomial-time algorithms in the model."),
        ("SAT and proof-complexity experiments for bounded instances.", "Automated search for restricted circuit lower bounds.", "Adversarial review for nonuniformity or hidden super-polynomial steps."),
        "Finite search or restricted-model lower bounds do not settle P versus NP.",
        _COMMON_ACCEPTANCE),
)

_INDEX = {problem.id: problem for problem in PROBLEMS}


def list_problems() -> tuple[MillenniumProblem, ...]:
    """Return all six registered research tracks in stable order."""
    return PROBLEMS


def get_problem(problem_id: str) -> MillenniumProblem:
    """Return a problem by stable ID; raise KeyError for unknown IDs."""
    try:
        return _INDEX[problem_id]
    except KeyError as exc:
        raise KeyError(f"unknown Millennium problem: {problem_id}") from exc


def research_plan(problem_id: str) -> dict[str, object]:
    """Return a machine-readable, non-certifying research plan."""
    problem = get_problem(problem_id)
    return {
        "problem": problem.to_dict(),
        "workflow": [
            "freeze_official_problem_statement",
            "build_definition_and_dependency_graph",
            "catalog_known_theorems_and_assumptions",
            "generate_falsifiable_subgoals",
            "run_bounded_computational_experiments",
            "attempt_general_proof",
            "formal_check_proof_artifact",
            "independent_adversarial_review",
            "record_reproduction_and_provenance",
        ],
        "claim_state": "PROPOSED",
        "solution_claim": False,
    }
