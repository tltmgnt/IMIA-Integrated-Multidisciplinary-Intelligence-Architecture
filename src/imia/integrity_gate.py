"""Combine independently assessed prover evidence and theorem axiom audits.

Caller must establish the theorem-name mapping and authenticate execution.
This gate is not a proof checker or a proof-validity judgment.
"""
from dataclasses import dataclass
from .lean_integrity import assess_integrity
from .prover_evidence import assess_prover_evidence_graph


@dataclass(frozen=True)
class IntegrityGate:
    prover_graph: object
    audits: tuple
    review_ready: bool
    proof_validity: str = "NOT_ASSESSED"


def assess_integrity_gate(items, root, reviews, statements, bundles,
        trusted_assumptions, correspondences, execution_bindings, evidence,
        *, policy, producer_environment, authenticate, runs, theorem_names,
        allowed_axioms):
    """Audit every reachable obligation, using caller-selected name bindings.

    The caller must independently verify that each name denotes the reviewed
    theorem and that the authenticated result represents the actual Lean run.
    """
    graph = assess_prover_evidence_graph(items, root, reviews, statements,
        bundles, trusted_assumptions, correspondences, execution_bindings,
        evidence, policy=policy, producer_environment=producer_environment,
        authenticate=authenticate)
    audits = []
    for assessment in graph.assessments:
        oid = assessment.obligation_id
        bundle, run, name = bundles.get(oid), runs.get(oid), theorem_names.get(oid)
        if bundle is None or run is None or name is None:
            audits.append((oid, None))
            continue
        try:
            audit = assess_integrity(run, theorem=bundle.theorem,
                candidate=bundle.candidate, result=bundle.result,
                theorem_name=name, allowed_axioms=allowed_axioms)
        except ValueError:
            audit = None
        audits.append((oid, audit))
    return IntegrityGate(graph, tuple(audits), graph.review_ready and
        bool(audits) and all(a is not None and a.accepted for _, a in audits))
