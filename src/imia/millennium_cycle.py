"""Three-track, six-campaign mathematical research cycle.

The module plans unrestricted mathematical questions while keeping each execution
finite, reproducible, and governed. It does not generate or certify proofs.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from .millennium import list_problems

TRACKS = (
    {
        "id": "mathematical_discovery",
        "purpose": "Pursue exact, analytic, structural, constructive, probabilistic, and conditional routes to the full target theorem.",
        "outputs": ["precise_claim", "proof_obligation_graph", "competing_routes", "uniform_bridge_obligations"],
    },
    {
        "id": "verification_engineering",
        "purpose": "Use Rust, Lean, exact computation, validated numerics, and independent checkers as supporting evidence.",
        "outputs": ["reproducible_artifacts", "formal_check_records", "counterexample_records", "independent_replay"],
    },
    {
        "id": "researchos_governance",
        "purpose": "Preserve assumptions, provenance, falsification outcomes, dependencies, and human-reviewed claim transitions.",
        "outputs": ["assumption_ledger", "provenance_manifest", "adversarial_review", "claim_state_decision"],
    },
)

DELIVERABLES = (
    {"id": "D1", "name": "Claim and quantifier specification", "acceptance": "Exact domain, objects, quantifiers, hypotheses, and success criteria are independently reviewed."},
    {"id": "D2", "name": "Proof-obligation graph", "acceptance": "Dependencies and missing bridge lemmas are explicit; graph is marked incomplete until reviewed."},
    {"id": "D3", "name": "Unbounded route portfolio", "acceptance": "At least two materially different routes per campaign, including assumptions and failure modes."},
    {"id": "D4", "name": "Uniform-bound program", "acceptance": "Every cutoff-dependent estimate identifies how dependence is removed or why the route cannot yet close."},
    {"id": "D5", "name": "Formal assurance package", "acceptance": "Pinned toolchain, theorem statements, axiom/dependency inventory, proof artifacts, and statement-fidelity review."},
    {"id": "D6", "name": "Evidence and counterexample dossier", "acceptance": "Every experiment has scope, parameters, provenance, reproducibility data, and explicit non-implications."},
    {"id": "D7", "name": "Research decision report", "acceptance": "Next lemmas are ranked by leverage, feasibility, and falsifiability—not benchmark score alone."},
)

# Each route is a distinct mathematical strategy, not a claim that the strategy
# is known to succeed. The bridge field names the unrestricted theorem still needed.
ROUTES: dict[str, tuple[dict[str, str], ...]] = {
    "riemann-hypothesis": (
        {
            "id": "rh-global-analytic",
            "approach": "Exact analytic identities and global zero-counting",
            "target": "Derive a global analytic argument controlling every nontrivial zero, using the functional equation, explicit formulae, and zero-counting structure.",
            "bridge": "A theorem covering the complete critical strip and all nontrivial zeros, not merely a finite height window.",
            "falsification": "Attack each proposed positivity, contour, and zero-free estimate with explicit hypotheses, boundary cases, and certified interval counterexample searches.",
        },
        {
            "id": "rh-equivalent-criteria",
            "approach": "Equivalent criteria and uniform positivity/inequality formulations",
            "target": "Select an equivalent criterion and seek a structural positivity or uniform inequality proof independent of numerical truncation.",
            "bridge": "Prove equivalence under the full analytic hypotheses and establish the criterion uniformly over its entire domain.",
            "falsification": "Search for failures in finite exact coefficients or certified ranges, then isolate which inference requires a genuinely global estimate.",
        },
    ),
    "navier-stokes": (
        {
            "id": "ns-critical-estimates",
            "approach": "Scale-invariant a priori estimates",
            "target": "Develop critical Sobolev/Besov or other scale-invariant estimates that control the solution in the exact Clay data class.",
            "bridge": "An estimate uniform in approximation level and valid for all time, with hypotheses derived from the equations and initial data.",
            "falsification": "Test scaling, endpoint embeddings, concentration scenarios, and possible circular use of the desired regularity conclusion.",
        },
        {
            "id": "ns-concentration-vorticity",
            "approach": "Vorticity dynamics, depletion, and concentration-compactness",
            "target": "Characterize possible concentration or vorticity-stretching mechanisms and prove either their exclusion or a qualifying breakdown construction.",
            "bridge": "A rigorous global exclusion theorem or a valid finite-time singularity example in the precise admissible class.",
            "falsification": "Construct adversarial profiles and limiting sequences; check whether proposed depletion conditions are preserved by the flow.",
        },
    ),
    "yang-mills-mass-gap": (
        {
            "id": "ym-constructive-continuum",
            "approach": "Constructive continuum limit and renormalization-group control",
            "target": "Construct the four-dimensional theory through controlled approximations while preserving the required axioms, locality, gauge invariance, and positivity.",
            "bridge": "A nontrivial continuum theory satisfying the required axioms, with limits and bounds uniform in lattice spacing and volume.",
            "falsification": "Stress-test reflection positivity, locality, gauge invariance, scaling bounds, and consistency of all limiting procedures.",
        },
        {
            "id": "ym-spectral-gap",
            "approach": "Nonperturbative spectral and correlation inequalities",
            "target": "Derive uniform correlation decay or Hamiltonian spectral estimates that force a strictly positive gap.",
            "bridge": "A strictly positive lower bound that survives the continuum and infinite-volume limits in the constructed theory.",
            "falsification": "Search for low-energy sequences, loss of compactness, and bounds that collapse as regulators are removed.",
        },
    ),
    "hodge-conjecture": (
        {
            "id": "hodge-cycle-construction",
            "approach": "Geometric construction of algebraic cycles",
            "target": "Construct cycles for broad structural classes using products, projective bundles, correspondences, and functorial operations.",
            "bridge": "A theorem spanning every smooth projective complex variety and every rational Hodge class of the required degree.",
            "falsification": "Check coefficient fields, codimension, functorial compatibility, and examples that defeat proposed cycle-generation rules.",
        },
        {
            "id": "hodge-motives-deformation",
            "approach": "Hodge structures, motives, and deformation/invariance",
            "target": "Investigate whether structural properties of Hodge classes force algebraicity through deformation, specialization, or motivic mechanisms.",
            "bridge": "A valid general argument that transfers the relevant class to algebraic cycles without strengthening rational Hodge to integral Hodge.",
            "falsification": "Probe degeneration and specialization hypotheses, rational coefficients, and known distinctions between Hodge and integral Hodge classes.",
        },
    ),
    "birch-swinnerton-dyer": (
        {
            "id": "bsd-descent-selmer",
            "approach": "Descent, Selmer groups, and arithmetic rank",
            "target": "Relate algebraic rank to Selmer data and control the Tate–Shafarevich contribution under the exact hypotheses.",
            "bridge": "Both inequalities needed for rank equality for the full stated class, with all finiteness and auxiliary assumptions justified.",
            "falsification": "Test descent bounds, rank growth, visibility, and every use of conjectural finiteness or unproved hypotheses.",
        },
        {
            "id": "bsd-l-function-heights",
            "approach": "Analytic L-function, heights, and leading-term formula",
            "target": "Connect the order of vanishing and leading coefficient to regulators, periods, Tamagawa factors, torsion, and the Tate–Shafarevich group.",
            "bridge": "A proof of the full leading-term formula, not merely finite Euler-factor agreement or rank equality in selected cases.",
            "falsification": "Use certified analytic computations and exact arithmetic to test normalization, local factors, exceptional cases, and hidden hypotheses.",
        },
    ),
    "p-vs-np": (
        {
            "id": "pnp-uniform-algorithm",
            "approach": "P = NP route: uniform polynomial-time construction",
            "target": "Seek a single uniform deterministic polynomial-time algorithm deciding an NP-complete language, with a proof of correctness and resource bounds.",
            "bridge": "A complete algorithm and proof that its runtime is polynomial in input length for every input, with no hidden advice, nonuniformity, or unbounded subroutine.",
            "falsification": "Audit worst-case input families, encoding dependence, arithmetic costs, oracle assumptions, and every claimed polynomial bound.",
        },
        {
            "id": "pnp-general-lower-bound",
            "approach": "P != NP route: general lower bounds and barrier-aware methods",
            "target": "Develop a lower-bound argument that applies to all polynomial-time algorithms in a precisely fixed standard model, using circuit, proof, communication, algebraic, or structural methods.",
            "bridge": "A model-robust asymptotic lower bound excluding every polynomial-time algorithm for an NP-complete language, while addressing relevant barriers.",
            "falsification": "Red-team relativization, natural-proofs and algebrization implications where applicable; search for model loopholes, nonuniform assumptions, and restricted-class overgeneralization.",
        },
    ),
}


def research_cycle_plan(
    cycle_id: str,
    *,
    total_execution_budget: int = 600,
    per_problem_budget: int = 100,
) -> dict[str, Any]:
    """Build a three-track plan for all six campaigns; no research is auto-executed."""
    if not isinstance(cycle_id, str) or not cycle_id.strip():
        raise ValueError("cycle_id must be a non-empty string")
    if total_execution_budget <= 0 or per_problem_budget <= 0:
        raise ValueError("execution budgets must be positive integers")
    if per_problem_budget * len(list_problems()) > total_execution_budget:
        raise ValueError("per-problem budgets exceed the total execution budget")

    campaigns = []
    for problem in list_problems():
        routes = deepcopy(list(ROUTES[problem.id]))
        campaigns.append({
            "problem": problem.to_dict(),
            "routes": routes,
            "minimum_distinct_routes": 2,
            "mathematical_scope": "UNRESTRICTED_TARGET; finite executions are supporting evidence only",
            "execution_budget": per_problem_budget,
            "required_bridge": "At least one explicit theorem-level bridge from intermediate results to the full quantified target.",
            "claim_state": "PROPOSED",
            "solution_claim": False,
        })

    plan = {
        "schema": "imia.unbounded-mathematical-cycle.v1",
        "cycle_id": cycle_id.strip(),
        "status": "PLANNED_NOT_EXECUTED",
        "tracks": deepcopy(list(TRACKS)),
        "campaigns": campaigns,
        "deliverables": deepcopy(list(DELIVERABLES)),
        "execution_policy": {
            "total_execution_budget": total_execution_budget,
            "per_problem_budget": per_problem_budget,
            "scope_is_not_budget_limited": True,
            "meaning": "Budgets constrain each finite execution, not the mathematical domain, theorem quantifiers, or future research routes.",
            "bounded_results_role": ["lemma_candidate", "counterexample_search", "conjecture_generator", "certificate", "diagnostic"],
            "prohibited_inference": "A finite computation, successful build, formal compilation, or certificate check is not by itself an unrestricted theorem.",
        },
        "governance": {
            "automatic_claim_promotion": False,
            "human_statement_fidelity_review_required": True,
            "independent_adversarial_review_required": True,
            "preserve_failed_and_inconclusive_runs": True,
            "revalidate_official_problem_status_before_campaign": True,
        },
        "claim_state": "PROPOSED",
        "solution_claim": False,
    }
    errors = validate_research_cycle_plan(plan)
    if errors:
        raise ValueError("generated research cycle is invalid: " + "; ".join(errors))
    return plan


def validate_research_cycle_plan(plan: dict[str, Any]) -> list[str]:
    """Validate plan structure and fail closed on scope/governance regressions."""
    errors: list[str] = []
    if plan.get("schema") != "imia.unbounded-mathematical-cycle.v1":
        errors.append("unsupported research-cycle schema")
    expected_ids = [problem.id for problem in list_problems()]
    campaigns = plan.get("campaigns", [])
    actual_ids = [item.get("problem", {}).get("id") for item in campaigns]
    if actual_ids != expected_ids:
        errors.append("campaigns must contain all six registered problems in canonical order")
    for campaign in campaigns:
        problem_id = campaign.get("problem", {}).get("id", "<unknown>")
        routes = campaign.get("routes", [])
        route_ids = [route.get("id") for route in routes]
        if len(routes) < 2 or len(set(route_ids)) != len(route_ids):
            errors.append(f"{problem_id}: at least two distinct routes are required")
        for route in routes:
            for field in ("approach", "target", "bridge", "falsification"):
                if not isinstance(route.get(field), str) or not route[field].strip():
                    errors.append(f"{problem_id}: route {route.get('id')} missing {field}")
        if campaign.get("solution_claim") is not False:
            errors.append(f"{problem_id}: solution_claim must remain false")
        if campaign.get("mathematical_scope") != "UNRESTRICTED_TARGET; finite executions are supporting evidence only":
            errors.append(f"{problem_id}: mathematical scope was narrowed or ambiguously declared")
    if plan.get("solution_claim") is not False:
        errors.append("cycle solution_claim must remain false")
    if plan.get("governance", {}).get("automatic_claim_promotion") is not False:
        errors.append("automatic claim promotion must remain disabled")
    budget = plan.get("execution_policy", {})
    if budget.get("scope_is_not_budget_limited") is not True:
        errors.append("execution budgets must not restrict mathematical scope")
    return errors
