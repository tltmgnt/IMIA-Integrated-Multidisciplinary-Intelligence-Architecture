"""Conservative formalization scaffolds for six Millennium research tracks.

These records identify mathematical objects and open targets for subsequent
formalization. They are not Lean declarations, complete definitions, or proofs.
Every package requires source review against the current official problem text.
"""
from __future__ import annotations
import argparse
import json
from dataclasses import asdict, dataclass
from typing import Any
from .millennium import get_problem, list_problems

SCHEMA = "imia.millennium.formalization.v1"
PACKAGE_STATUS = "DRAFT_REQUIRES_SOURCE_REVIEW"
TARGET_STATUS = "OPEN_RESEARCH_TARGET"
NOT_FORMALIZED = "NOT_FORMALIZED"

@dataclass(frozen=True)
class MathematicalObject:
    id: str
    name: str
    domain: str
    informal_specification: str
    formalization_status: str = NOT_FORMALIZED

@dataclass(frozen=True)
class ResearchTarget:
    id: str
    kind: str
    statement: str
    quantifier_scope: str
    assumptions: tuple[str, ...] = ()
    prerequisite_target_ids: tuple[str, ...] = ()
    status: str = TARGET_STATUS
    lean_declaration: str | None = None

@dataclass(frozen=True)
class ProblemFormalization:
    problem_id: str
    schema: str
    package_status: str
    statement_source_status: str
    mathematical_objects: tuple[MathematicalObject, ...]
    targets: tuple[ResearchTarget, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

_OBJECTS = {
    "riemann-hypothesis": (
        ("zeta-function", "Riemann zeta function", "analytic number theory", "The complex function initially defined by its Dirichlet series in its domain of convergence and continued analytically."),
        ("nontrivial-zero", "Nontrivial zero", "complex analysis", "A zero of the analytically continued zeta function outside the trivial-zero family; exact exclusions require source review."),
        ("critical-strip", "Critical strip", "complex analysis", "The conventional strip 0 < Re(s) < 1 in which nontrivial zeros are considered."),
    ),
    "navier-stokes": (
        ("velocity-field", "Velocity field", "partial differential equations", "A time-dependent vector field describing incompressible fluid velocity on the domain fixed by the official formulation."),
        ("pressure-field", "Pressure field", "partial differential equations", "A scalar field coupled to velocity through the incompressible Navier–Stokes equations."),
        ("initial-data", "Initial data", "functional analysis", "The admissible divergence-free initial velocity and associated data class; precise regularity and domain conditions remain to be frozen."),
    ),
    "yang-mills-mass-gap": (
        ("gauge-group", "Compact simple gauge group", "Lie theory", "The compact simple group specified by the chosen Clay formulation and associated gauge symmetry."),
        ("quantum-yang-mills-theory", "Quantum Yang–Mills theory", "mathematical physics", "A nontrivial four-dimensional quantum field theory satisfying the required axioms; construction details are part of the open problem."),
        ("mass-gap", "Positive mass gap", "spectral theory", "A strictly positive lower spectral threshold above the vacuum in the appropriate reconstructed theory."),
    ),
    "hodge-conjecture": (
        ("smooth-projective-variety", "Smooth projective complex variety", "algebraic geometry", "A smooth projective variety over the complex numbers, with dimension and ambient context to be specified."),
        ("rational-hodge-class", "Rational Hodge class", "Hodge theory", "A rational cohomology class in the (p,p)-component of the Hodge decomposition."),
        ("algebraic-cycle-class", "Algebraic cycle class", "intersection theory", "The cohomology class associated with an algebraic cycle of specified codimension."),
    ),
    "birch-swinnerton-dyer": (
        ("elliptic-curve", "Elliptic curve over Q", "arithmetic geometry", "A nonsingular genus-one curve with a specified rational point, represented in a model whose hypotheses are to be fixed."),
        ("l-function", "Hasse–Weil L-function", "analytic number theory", "The L-function attached to the elliptic curve, including analytic continuation and behavior at s=1 required by the formulation."),
        ("mordell-weil-rank", "Mordell–Weil rank", "arithmetic geometry", "The rank of the finitely generated group of rational points on the elliptic curve."),
        ("analytic-order", "Analytic order of vanishing", "complex analysis", "The order of vanishing of the relevant L-function at s=1, when its analytic behavior is established."),
    ),
    "p-vs-np": (
        ("deterministic-machine", "Deterministic polynomial-time machine", "computational complexity", "A deterministic machine in a fixed standard model whose running time is bounded by a polynomial in input length."),
        ("nondeterministic-machine", "Nondeterministic polynomial-time machine", "computational complexity", "A nondeterministic machine with polynomially bounded computation on the fixed model."),
        ("language-classes", "Complexity classes P and NP", "computational complexity", "The languages decidable in deterministic polynomial time and verifiable in nondeterministic polynomial time, respectively."),
    ),
}

def _build(problem_id: str) -> ProblemFormalization:
    problem = get_problem(problem_id)
    objects = tuple(
        MathematicalObject(id=f"{problem_id}:{item[0]}", name=item[1], domain=item[2], informal_specification=item[3])
        for item in _OBJECTS[problem_id]
    )
    target = ResearchTarget(
        id=f"{problem_id}:main-target",
        kind="MILLENNIUM_PROBLEM_TARGET",
        statement=problem.target,
        quantifier_scope="Universal/general statement as specified by the official problem; exact quantifiers and hypotheses require source review.",
    )
    return ProblemFormalization(
        problem_id=problem_id,
        schema=SCHEMA,
        package_status=PACKAGE_STATUS,
        statement_source_status="OFFICIAL_STATEMENT_NOT_YET_FROZEN",
        mathematical_objects=objects,
        targets=(target,),
        limitations=(
            "Object descriptions are orientation scaffolds, not complete formal definitions.",
            "The target statement is inherited from IMIA's research registry and must be checked against the current official Clay statement.",
            "No Lean declaration, proof, or theorem-verification result is created by this package.",
            "The target remains open; computational examples cannot establish the universal claim.",
            "Assumptions and prerequisite target edges are intentionally empty until reviewed and sourced.",
        ),
    )

_PACKAGES = {problem.id: _build(problem.id) for problem in list_problems()}

def list_formalizations() -> tuple[ProblemFormalization, ...]:
    """Return all six draft packages in stable registry order."""
    return tuple(_PACKAGES[problem.id] for problem in list_problems())

def get_formalization(problem_id: str) -> ProblemFormalization:
    """Return a draft package for one known Millennium problem."""
    try:
        return _PACKAGES[problem_id]
    except KeyError as exc:
        raise KeyError(f"unknown Millennium problem: {problem_id}") from exc

def validate_formalization(package: ProblemFormalization) -> list[str]:
    errors: list[str] = []
    try:
        problem = get_problem(package.problem_id)
    except KeyError:
        return ["unknown Millennium problem"]
    if package.schema != SCHEMA:
        errors.append("unsupported formalization schema")
    if package.package_status != PACKAGE_STATUS:
        errors.append("package must remain in draft/source-review status")
    if package.statement_source_status != "OFFICIAL_STATEMENT_NOT_YET_FROZEN":
        errors.append("official statement status requires a reviewed source workflow")
    object_ids = [item.id for item in package.mathematical_objects]
    if len(object_ids) != len(set(object_ids)):
        errors.append("mathematical object ids must be unique")
    target_ids = [item.id for item in package.targets]
    if len(target_ids) != len(set(target_ids)):
        errors.append("research target ids must be unique")
    for item in package.mathematical_objects:
        if not item.name.strip() or not item.informal_specification.strip():
            errors.append(f"mathematical object is incomplete: {item.id}")
        if item.formalization_status != NOT_FORMALIZED:
            errors.append(f"object cannot be marked formalized by scaffold: {item.id}")
    for target in package.targets:
        if not target.statement.strip():
            errors.append(f"research target statement is empty: {target.id}")
        if target.status != TARGET_STATUS:
            errors.append(f"target must remain open: {target.id}")
        if target.lean_declaration is not None:
            errors.append(f"scaffold cannot claim a Lean declaration: {target.id}")
        if any(ref not in target_ids for ref in target.prerequisite_target_ids):
            errors.append(f"target has unknown prerequisite: {target.id}")
    if len(package.targets) != 1 or package.targets[0].statement != problem.target:
        errors.append("main target must match the registered problem statement")
    return errors

def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m imia.millennium_formalization")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    show = sub.add_parser("show")
    show.add_argument("problem_id", choices=[item.id for item in list_problems()])
    args = parser.parse_args()
    result = [item.to_dict() for item in list_formalizations()] if args.command == "list" else get_formalization(args.problem_id).to_dict()
    print(json.dumps(result, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
