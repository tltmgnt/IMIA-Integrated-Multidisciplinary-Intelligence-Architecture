"""Problem-specific research adapters for the seven Millennium Prize Problems.

The registry supplies scope and evidence requirements, not theorem solutions.
Open problems remain open; the Poincare Conjecture is marked solved and is
available only as a historical/positive-control benchmark.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Mapping


OPEN = "OPEN"
SOLVED = "SOLVED"
FORMALIZATION_UNASSESSED = "NOT_ASSESSED"


@dataclass(frozen=True)
class ProblemAdapter:
    problem_id: str
    title: str
    status: str
    statement_summary: str
    research_scope: str
    known_boundary: str
    research_tracks: tuple[str, ...]
    required_evidence: tuple[str, ...]
    formalization_status: str = FORMALIZATION_UNASSESSED

    def validate(self) -> None:
        for name in ("problem_id", "title", "statement_summary",
                     "research_scope", "known_boundary"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(name + " is required")
        if self.status not in {OPEN, SOLVED}:
            raise ValueError("status must be OPEN or SOLVED")
        if not self.research_tracks or not self.required_evidence:
            raise ValueError("research tracks and evidence requirements are required")
        if len(set(self.research_tracks)) != len(self.research_tracks):
            raise ValueError("research tracks must be unique")
        if self.formalization_status != FORMALIZATION_UNASSESSED:
            raise ValueError("catalogue must not assert formalization completion")


@dataclass(frozen=True)
class ProblemResearchSpec:
    spec_id: str
    problem_id: str
    problem_status: str
    research_question: str
    conjecture_or_target: str
    scope_boundary: str
    required_tracks: tuple[str, ...]
    required_evidence: tuple[str, ...]
    proof_validity: str
    claim_state_mutated: bool
    spec_sha256: str


def _digest(payload: Mapping[str, object]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


_ADAPTERS = (
    ProblemAdapter(
        "riemann-hypothesis", "Riemann Hypothesis", OPEN,
        "Every nontrivial zero of the analytically continued Riemann zeta function has real part one half.",
        "Complex analysis, analytic number theory, zeta and L-functions, zero distributions, and explicit formulae.",
        "Computational verification of finitely many zeros is not a proof for all nontrivial zeros.",
        ("analytic-number-theory", "zero-free-regions", "explicit-formula",
         "equivalent-criteria", "counterexample-search"),
        ("precise-definition-and-domain", "dependency-and-assumption-audit",
         "proof-or-counterexample", "independent-formal-check",
         "reproducible-computational-evidence"),
    ),
    ProblemAdapter(
        "p-vs-np", "P versus NP", OPEN,
        "Determine whether every decision problem whose solutions can be verified in polynomial time can also be solved in polynomial time; equivalently, whether P equals NP.",
        "Complexity-theoretic models, reductions, circuit and proof complexity, lower bounds, and relativization/natural-proof barriers.",
        "Finite exhaustive search, empirical runtime, or lower bounds for restricted models do not settle P versus NP.",
        ("complexity-definitions", "reduction-analysis", "circuit-lower-bounds",
         "proof-complexity", "barrier-analysis"),
        ("machine-model-and-encoding", "quantifier-and-asymptotic-audit",
         "proof-or-counterexample", "independent-formal-check",
         "reproducible-computational-evidence"),
    ),
    ProblemAdapter(
        "navier-stokes", "Navier–Stokes Existence and Smoothness", OPEN,
        "For the specified three-dimensional incompressible Navier–Stokes problem, establish global existence and smoothness for the required data, or demonstrate a qualifying breakdown.",
        "Three-dimensional incompressible equations, admissible initial data, weak/strong solutions, regularity criteria, and blow-up analysis.",
        "Numerical simulations and regularity in two dimensions or restricted settings do not settle the stated three-dimensional problem.",
        ("pde-formulation", "weak-solution-theory", "regularity-estimates",
         "blow-up-criteria", "numerical-counterexample-screening"),
        ("equation-and-domain-specification", "initial-data-and-boundary-conditions",
         "analytic-proof-or-qualifying-breakdown", "independent-formal-check",
         "numerical-method-and-error-audit"),
    ),
    ProblemAdapter(
        "yang-mills", "Yang–Mills Existence and Mass Gap", OPEN,
        "Establish the existence of a mathematically rigorous quantum Yang–Mills theory in four-dimensional spacetime for a specified compact simple gauge group and prove a positive mass gap.",
        "Axiomatic/constructive quantum field theory, gauge theory, continuum limit, Hilbert-space construction, and spectral gap.",
        "Perturbative calculations, lattice evidence, and physics heuristics alone do not establish the required continuum mathematical construction and mass gap.",
        ("gauge-theory-foundations", "constructive-qft", "continuum-limit",
         "hilbert-space-and-observables", "spectral-gap"),
        ("gauge-group-and-axioms", "construction-and-limit-proof",
         "positive-spectral-gap-proof", "independent-formal-check",
         "numerical-or-lattice-error-audit"),
    ),
    ProblemAdapter(
        "hodge-conjecture", "Hodge Conjecture", OPEN,
        "For a smooth projective complex algebraic variety, determine whether every rational cohomology class of the appropriate Hodge type is a rational linear combination of classes of algebraic cycles.",
        "Algebraic cycles, rational cohomology, Hodge decomposition, cycle class maps, and dimension-specific cases.",
        "The integral Hodge conjecture is a different and generally false strengthening; it must not be substituted for the rational statement.",
        ("variety-and-cohomology-formalization", "cycle-class-map",
         "known-cases-and-obstructions", "rational-coefficient-control",
         "counterexample-search"),
        ("smooth-projective-hypotheses", "rational-versus-integral-coefficients",
         "cycle-construction-or-obstruction", "independent-formal-check",
         "example-computation-audit"),
    ),
    ProblemAdapter(
        "birch-swinnerton-dyer", "Birch and Swinnerton-Dyer Conjecture", OPEN,
        "Relate the rank of an elliptic curve over the rationals to the order of vanishing of its L-function at s=1, with the full leading-coefficient formula involving arithmetic invariants.",
        "Elliptic curves over Q, Mordell–Weil rank, analytic rank, Tate–Shafarevich group, regulators, periods, and Tamagawa factors.",
        "Agreement of computed ranks for finite databases or partial rank cases does not prove the general conjecture or the full leading-term formula.",
        ("elliptic-curve-models", "analytic-continuation-and-l-functions",
         "algebraic-versus-analytic-rank", "leading-coefficient-formula",
         "sha-and-finiteness-obligations"),
        ("curve-and-field-hypotheses", "rank-definition-and-l-function-normalization",
         "rank-equality-and-leading-term-proof", "independent-formal-check",
         "arithmetic-computation-audit"),
    ),
    ProblemAdapter(
        "poincare-conjecture", "Poincaré Conjecture", SOLVED,
        "Every closed, simply connected three-dimensional manifold is homeomorphic to the three-dimensional sphere.",
        "Historical theorem reconstruction, formalization studies, and positive-control tests of the research pipeline.",
        "The conjecture was proved by Grigori Perelman; this adapter must not label it an open Millennium problem or claim a new solution.",
        ("historical-proof-structure", "three-manifold-topology",
         "ricci-flow-and-surgery", "formalization-benchmark"),
        ("historical-source-and-proof-provenance",
         "statement-equivalence-audit", "formalization-coverage-report",
         "independent-reproduction", "human-review"),
    ),
)

PROBLEM_ADAPTERS = {item.problem_id: item for item in _ADAPTERS}
for _adapter in _ADAPTERS:
    _adapter.validate()


def list_problem_adapters(include_solved: bool = True) -> tuple[ProblemAdapter, ...]:
    """Return the seven adapters in canonical display order."""
    return tuple(item for item in _ADAPTERS if include_solved or item.status == OPEN)


def get_problem_adapter(problem_id: str) -> ProblemAdapter:
    try:
        return PROBLEM_ADAPTERS[problem_id]
    except KeyError as exc:
        raise ValueError("unknown Millennium problem adapter: " + str(problem_id)) from exc


def create_research_spec(
    problem_id: str,
    *,
    spec_id: str,
    research_question: str,
    conjecture_or_target: str,
) -> ProblemResearchSpec:
    """Create a problem-scoped research contract without asserting a result."""
    adapter = get_problem_adapter(problem_id)
    for name, value in (("spec_id", spec_id), ("research_question", research_question),
                        ("conjecture_or_target", conjecture_or_target)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(name + " is required")
    if adapter.status == SOLVED:
        allowed = {"historical-proof-structure", "formalization-benchmark",
                   "formalization-coverage", "reproduction"}
        if not any(term in research_question.lower() for term in allowed):
            raise ValueError(
                "the solved Poincare problem is restricted to historical or validation research"
            )
    payload = {
        "spec_id": spec_id, "problem_id": adapter.problem_id,
        "problem_status": adapter.status,
        "research_question": research_question,
        "conjecture_or_target": conjecture_or_target,
        "scope_boundary": adapter.known_boundary,
        "required_tracks": list(adapter.research_tracks),
        "required_evidence": list(adapter.required_evidence),
        "proof_validity": "NOT_VERIFIED", "claim_state_mutated": False,
    }
    return ProblemResearchSpec(
        spec_id=spec_id, problem_id=adapter.problem_id,
        problem_status=adapter.status, research_question=research_question,
        conjecture_or_target=conjecture_or_target,
        scope_boundary=adapter.known_boundary,
        required_tracks=adapter.research_tracks,
        required_evidence=adapter.required_evidence,
        proof_validity="NOT_VERIFIED", claim_state_mutated=False,
        spec_sha256=_digest(payload),
    )


def validate_research_spec(spec: ProblemResearchSpec) -> None:
    """Validate catalog binding and deterministic spec integrity."""
    adapter = get_problem_adapter(spec.problem_id)
    if spec.problem_status != adapter.status:
        raise ValueError("problem status does not match canonical adapter")
    if spec.proof_validity != "NOT_VERIFIED" or spec.claim_state_mutated is not False:
        raise ValueError("research spec cannot promote proof validity or mutate claim state")
    expected = create_research_spec(
        spec.problem_id, spec_id=spec.spec_id,
        research_question=spec.research_question,
        conjecture_or_target=spec.conjecture_or_target,
    )
    if spec != expected:
        raise ValueError("research spec content or digest mismatch")
