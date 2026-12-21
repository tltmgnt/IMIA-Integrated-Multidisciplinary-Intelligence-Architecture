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
            "id": self.id,
            "title": self.title,
            "field": self.field,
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
        id="riemann-hypothesis",
        title="Riemann Hypothesis",
        field="analytic number theory",
        target=(
            "Prove that every nontrivial zero rho of the analytically continued "
            "Riemann zeta function has Re(rho) = 1/2."
        ),
        core_obligations=(
            "Specify the analytic continuation and functional equation being used.",
            "Control all nontrivial zeros, not merely a finite computed range.",
            "Bridge any computational evidence to a uniform theorem.",
        ),
        computational_support=(
            "High-precision zero computations for falsification and exploration.",
            "Interval-arithmetic checks with explicit error bounds.",
            "Symbolic exploration of equivalent criteria and explicit formulas.",
        ),
        formal_verification_boundary=(
            "Formalize definitions, cited lemmas, and proof steps; finite zero checks "
            "cannot establish the universal statement."
        ),
        acceptance_criteria=_COMMON_ACCEPTANCE,
    ),
    MillenniumProblem(
        id="navier-stokes",
        title="Navier–Stokes Existence and Smoothness",
        field="nonlinear partial differential equations",
        target=(
            "Resolve the Clay formulation for three-dimensional incompressible "
            "Navier–Stokes on the specified domain and data class: establish global "
            "existence and smoothness, or provide a qualifying breakdown example."
        ),
        core_obligations=(
            "Freeze the exact Clay problem statement, domain, forcing, and initial-data class.",
            "Track energy inequalities and regularity assumptions without circularity.",
            "Prove global regularity or construct a valid finite-time singularity.",
        ),
        computational_support=(
            "Numerical PDE experiments for conjecture generation only.",
            "Validated numerics and rigorous a posteriori bounds where applicable.",
            "Scaling, blow-up scenario, and stability analysis.",
        ),
        formal_verification_boundary=(
            "Formalize functional-analytic lemmas and estimates; numerical simulations "
            "alone cannot prove global regularity or singularity."
        ),
        acceptance_criteria=_COMMON_ACCEPTANCE,
    ),
    MillenniumProblem(
        id="yang-mills-mass-gap",
        title="Yang–Mills Existence and Mass Gap",
        field="mathematical physics",
        target=(
            "Construct a nontrivial quantum Yang–Mills theory on four-dimensional "
            "space-time for a compact simple gauge group and prove a strictly positive "
            "mass gap under the Clay formulation."
        ),
        core_obligations=(
            "Specify the gauge group, observables, axioms, and continuum construction.",
            "Establish existence and nontriviality of the quantum field theory.",
            "Derive a positive spectral gap with rigorous control of limits.",
        ),
        computational_support=(
            "Lattice gauge calculations as exploratory evidence.",
            "Renormalization and scaling experiments with explicit finite-size limitations.",
            "Symbolic checks of identities and candidate bounds.",
        ),
        formal_verification_boundary=(
            "Formalize algebraic and analytic components; discretized or perturbative "
            "evidence does not establish the continuum theory."
        ),
        acceptance_criteria=_COMMON_ACCEPTANCE,
    ),
    MillenniumProblem(
        id="hodge-conjecture",
        title="Hodge Conjecture",
        field="algebraic geometry",
        target=(
            "For a smooth projective complex variety, prove that every rational "
            "cohomology class of type (p,p) is a rational linear combination of "
            "classes of algebraic cycles of codimension p."
        ),
        core_obligations=(
            "Make smoothness, projectivity, coefficients, and codimension explicit.",
            "Distinguish rational Hodge classes from integral or other coefficient variants.",
            "Construct algebraic cycles or prove the required span statement.",
        ),
        computational_support=(
            "Exact computations in cohomology rings for bounded examples.",
            "Computer algebra exploration of cycle classes and intersection pairings.",
            "Search for counterexamples to proposed stronger variants.",
        ),
        formal_verification_boundary=(
            "Formalize definitions and algebraic-geometric lemmas; examples and "
            "dimension-specific results do not prove the general conjecture."
        ),
        acceptance_criteria=_COMMON_ACCEPTANCE,
    ),
    MillenniumProblem(
        id="birch-swinnerton-dyer",
        title="Birch and Swinnerton-Dyer Conjecture",
        field="arithmetic geometry",
        target=(
            "Relate the rank of an elliptic curve over the rationals to the order "
            "of vanishing at s=1 of its Hasse–Weil L-function, together with the "
            "leading-term formula in the full conjecture."
        ),
        core_obligations=(
            "Separate the rank-equals-analytic-rank statement from the leading-coefficient formula.",
            "State hypotheses and the exact version of the L-function and arithmetic invariants.",
            "Prove both directions and account for the full leading-term expression.",
        ),
        computational_support=(
            "Elliptic-curve arithmetic and descent computations.",
            "High-precision L-function evaluation with certified error bounds.",
            "Search bounded conductor/rank ranges for conjecture testing, not universal proof.",
        ),
        formal_verification_boundary=(
            "Formalize elliptic-curve definitions and cited theorems; finite curve databases "
            "cannot establish the universal statement."
        ),
        acceptance_criteria=_COMMON_ACCEPTANCE,
    ),
    MillenniumProblem(
        id="p-vs-np",
        title="P versus NP",
        field="computational complexity theory",
        target=(
            "Determine whether P = NP, using the standard deterministic polynomial-time "
            "complexity classes and a fully specified computational model."
        ),
        core_obligations=(
            "Fix the machine model and polynomial-time reductions.",
            "For P = NP, give a uniform polynomial-time algorithm for every NP language.",
            "For P != NP, prove a lower bound that applies to all polynomial-time algorithms "
            "in the stated model.",
        ),
        computational_support=(
            "SAT and proof-complexity experiments for bounded instances.",
            "Automated search for restricted circuit lower bounds.",
            "Adversarial review for hidden nonuniformity, model changes, or super-polynomial steps.",
        ),
        formal_verification_boundary=(
            "Formalize complexity definitions and reductions; exhaustive finite search "
            "or lower bounds for restricted models do not settle P versus NP."
        ),
        acceptance_criteria=_COMMON_ACCEPTANCE,
    ),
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
