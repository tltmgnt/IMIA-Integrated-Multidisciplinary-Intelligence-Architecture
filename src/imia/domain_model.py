"""Versioned domain-model contracts and independent-verification records.

Contracts describe minimum model fidelity; they do not validate mathematical truth.
Verifier records are attestations that require external review, not proof certificates.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

CONTRACT_VERSION = "imia.domain-model/1.0"
VERIFICATION_SCHEMA = "imia.independent-verification/1.0"
EXPERIMENT_CLASSES = {"SMOKE_TEST_ONLY", "DOMAIN_FAITHFUL_BOUNDED"}
VERIFICATION_OUTCOMES = {"MATCH", "MISMATCH", "INCONCLUSIVE"}


@dataclass(frozen=True)
class DomainModelContract:
    problem_id: str
    version: str
    target_statement: str
    model_scope: str
    assumptions: tuple[str, ...]
    required_components: tuple[str, ...]
    prohibited_substitutes: tuple[str, ...]
    evidence_requirements: tuple[str, ...]


_COMMON_EVIDENCE = (
    "frozen_inputs_with_sha256",
    "method_and_parameter_record",
    "environment_and_dependency_record",
    "limitations_and_counterexamples",
    "independent_verification_record",
)

_CONTRACTS = (
    DomainModelContract(
        "riemann-hypothesis", CONTRACT_VERSION,
        "Every nontrivial zero rho of the analytically continued Riemann zeta function has Re(rho)=1/2.",
        "A declared analytic criterion or zero-computation range explicitly connected to the registered universal statement.",
        ("analytic_continuation_and_functional_equation", "zero_or_criterion_definition",
         "precision_and_error_control", "uniform_argument_for_any_universal_claim"),
        ("statement_version", "analytic_object", "zero_range_or_criterion",
         "precision", "error_bound_method"),
        ("finite_reciprocal_square_sum", "unbounded_claim_from_finite_zero_checks"),
        _COMMON_EVIDENCE,
    ),
    DomainModelContract(
        "navier-stokes", CONTRACT_VERSION,
        "Resolve the registered three-dimensional incompressible Navier-Stokes existence and smoothness formulation.",
        "A specified 3D PDE problem with domain, forcing, initial-data class, solution concept, and regularity target.",
        ("dimension_3", "domain", "forcing", "initial_data_class", "incompressibility",
         "solution_concept", "regularity_target"),
        ("statement_version", "dimension", "domain", "forcing", "initial_data",
         "boundary_conditions", "discretization", "stability_conditions",
         "convergence_study", "error_control"),
        ("one_dimensional_discrete_diffusion", "heat_equation_surrogate"),
        _COMMON_EVIDENCE,
    ),
    DomainModelContract(
        "yang-mills-mass-gap", CONTRACT_VERSION,
        "Construct the registered nontrivial four-dimensional quantum Yang-Mills theory for a compact simple gauge group and prove a positive mass gap.",
        "A declared gauge group, observables, construction framework, regulator, continuum limit, and spectral-gap target.",
        ("compact_simple_gauge_group", "four_dimensional_spacetime", "gauge_observables",
         "construction_framework", "continuum_limit", "positive_spectral_gap"),
        ("statement_version", "gauge_group", "dimension", "action_or_observables",
         "gauge_treatment", "regulator", "finite_volume", "continuum_extrapolation",
         "uncertainty_analysis"),
        ("finite_u1_plaquette", "abelian_surrogate_for_nonabelian_theory"),
        _COMMON_EVIDENCE,
    ),
    DomainModelContract(
        "hodge-conjecture", CONTRACT_VERSION,
        "Every rational (p,p) cohomology class on a smooth projective complex variety is a rational linear combination of algebraic cycle classes.",
        "A specified smooth projective complex variety, rational cohomology class, codimension, and cycle-class map.",
        ("smooth_projective_complex_variety", "rational_cohomology", "hodge_type_p_p",
         "codimension", "algebraic_cycle_class_map"),
        ("statement_version", "variety", "dimension", "codimension",
         "cohomology_basis", "class_coefficients", "cycle_class_map",
         "coefficient_field", "arithmetic_mode"),
        ("simplicial_triangle_boundary", "simplicial_boundary_identity_as_hodge_evidence"),
        _COMMON_EVIDENCE,
    ),
    DomainModelContract(
        "birch-swinnerton-dyer", CONTRACT_VERSION,
        "Relate the Mordell-Weil rank of an elliptic curve over Q to the order of vanishing of its Hasse-Weil L-function at s=1, including the full leading-term formula.",
        "A specified elliptic curve over Q with arithmetic invariants and a declared analytic-rank and leading-term investigation.",
        ("elliptic_curve_over_Q", "minimal_model", "conductor",
         "mordell_weil_rank", "l_function_normalization", "analytic_rank",
         "leading_term_invariants"),
        ("statement_version", "curve", "minimal_model", "conductor",
         "bad_prime_handling", "local_factors", "l_function_precision",
         "analytic_continuation_assumptions", "rank_method", "error_bounds"),
        ("single_finite_field_point_count_as_bsd_proof",),
        _COMMON_EVIDENCE,
    ),
    DomainModelContract(
        "p-vs-np", CONTRACT_VERSION,
        "Determine whether standard deterministic polynomial-time complexity classes P and NP are equal.",
        "A declared computational model and language with a uniform algorithmic upper-bound or general lower-bound target.",
        ("computational_model", "language_or_problem", "polynomial_time_definition",
         "reduction_model", "uniformity"),
        ("statement_version", "computational_model", "language", "reduction_type",
         "resource_bound", "uniformity", "algorithm_or_lower_bound_target",
         "quantifier_scope"),
        ("finite_sat_enumeration_as_class_separation", "restricted_model_bound_as_general_lower_bound"),
        _COMMON_EVIDENCE,
    ),
)
CONTRACTS = {contract.problem_id: contract for contract in _CONTRACTS}


def list_domain_contracts() -> tuple[DomainModelContract, ...]:
    """Return the six contracts in stable registry order."""
    return _CONTRACTS


def get_domain_contract(problem_id: str) -> DomainModelContract:
    """Return a contract by stable problem ID."""
    try:
        return CONTRACTS[problem_id]
    except KeyError as exc:
        raise KeyError(f"unknown domain-model contract: {problem_id}") from exc


def contract_to_dict(contract: DomainModelContract) -> dict[str, Any]:
    """Serialize a contract using JSON-compatible values."""
    return {
        "schema": CONTRACT_VERSION,
        "problem_id": contract.problem_id,
        "target_statement": contract.target_statement,
        "model_scope": contract.model_scope,
        "assumptions": list(contract.assumptions),
        "required_components": list(contract.required_components),
        "prohibited_substitutes": list(contract.prohibited_substitutes),
        "evidence_requirements": list(contract.evidence_requirements),
    }


def validate_model_submission(model: dict[str, Any]) -> list[str]:
    """Validate declared model completeness and reject smoke-test relabeling.

    This is a structural gate. It cannot decide whether a mathematical model is
    faithful, whether assumptions are true, or whether a proof is valid.
    """
    if not isinstance(model, dict):
        return ["model must be an object"]
    problem_id = model.get("problem_id")
    if problem_id not in CONTRACTS:
        return ["unknown problem_id"]
    contract = CONTRACTS[problem_id]
    errors: list[str] = []
    if model.get("contract_version") != CONTRACT_VERSION:
        errors.append("contract_version must match the current domain-model contract")
    if model.get("experiment_class") not in EXPERIMENT_CLASSES:
        errors.append("experiment_class must be SMOKE_TEST_ONLY or DOMAIN_FAITHFUL_BOUNDED")
    if model.get("target_statement") != contract.target_statement:
        errors.append("target_statement does not match the registered contract target")
    if not isinstance(model.get("model_scope"), str) or not model["model_scope"].strip():
        errors.append("model_scope must be a non-empty string")
    if not isinstance(model.get("assumptions"), list) or not all(
        isinstance(item, str) and item.strip() for item in model.get("assumptions", [])
    ):
        errors.append("assumptions must be a list of non-empty strings")
    components = model.get("components")
    if not isinstance(components, dict):
        errors.append("components must be an object")
        components = {}
    if model.get("experiment_class") == "DOMAIN_FAITHFUL_BOUNDED":
        missing = sorted(set(contract.required_components) - set(components))
        if missing:
            errors.append("missing required domain components: " + ", ".join(missing))
    if model.get("experiment_class") == "SMOKE_TEST_ONLY" and not model.get("smoke_test_scope"):
        errors.append("smoke_test_scope is required for smoke-test records")
    return errors


def validate_independent_verification(record: dict[str, Any]) -> dict[str, Any]:
    """Validate the declared independence metadata for a reproduction record.

    Independence is self-attested here and must be reviewed externally. The
    function never upgrades a mathematical claim or certifies a theorem.
    """
    errors: list[str] = []
    if not isinstance(record, dict):
        return {"valid": False, "classification": "NOT_INDEPENDENT", "errors": ["record must be an object"]}
    if record.get("schema") != VERIFICATION_SCHEMA:
        errors.append("unsupported verification record schema")
    if record.get("verification_mode") != "INDEPENDENT_IMPLEMENTATION":
        errors.append("verification_mode must be INDEPENDENT_IMPLEMENTATION")
    candidate = record.get("candidate_implementation_id")
    verifier = record.get("verifier_implementation_id")
    if not isinstance(candidate, str) or not candidate.strip():
        errors.append("candidate_implementation_id is required")
    if not isinstance(verifier, str) or not verifier.strip():
        errors.append("verifier_implementation_id is required")
    if candidate == verifier:
        errors.append("candidate and verifier implementation IDs must differ")
    for field in ("frozen_input_sha256", "candidate_output_sha256", "verifier_output_sha256"):
        value = record.get(field)
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            errors.append(f"{field} must be a lowercase SHA-256 digest")
    if not record.get("separate_authoring_attested") is True:
        errors.append("separate_authoring_attested must be true")
    if not isinstance(record.get("comparison_method"), str) or not record["comparison_method"].strip():
        errors.append("comparison_method is required")
    outcome = record.get("outcome")
    if outcome not in VERIFICATION_OUTCOMES:
        errors.append("outcome must be MATCH, MISMATCH, or INCONCLUSIVE")
    elif outcome == "MATCH" and record.get("candidate_output_sha256") != record.get("verifier_output_sha256"):
        errors.append("MATCH outcome requires identical candidate and verifier output digests")
    elif outcome == "MISMATCH" and record.get("candidate_output_sha256") == record.get("verifier_output_sha256"):
        errors.append("MISMATCH outcome requires different candidate and verifier output digests")
    valid = not errors
    return {
        "valid": valid,
        "classification": "INDEPENDENT_REPRODUCTION_CANDIDATE" if valid else "NOT_INDEPENDENT",
        "errors": errors,
        "claim_promotion": False,
        "requires_external_independence_review": True,
    }
