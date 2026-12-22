"""Independent prover evidence assessment; trust and execution are caller supplied."""
from dataclasses import dataclass
from hashlib import sha256
from .execution_attestation import evaluate_attestation
from .execution_correspondence import assess_execution_correspondence_graph


@dataclass(frozen=True)
class ProverEvidence:
    obligation_id: str
    statement: object
    attestation: bytes


@dataclass(frozen=True)
class ProverAssessment:
    obligation_id: str
    errors: tuple[str, ...]
    accepted: bool
    proof_validity: str = "NOT_ASSESSED"


def assess_prover_evidence(evidence, bundle, *, obligation_id, policy,
                           producer_environment, authenticate):
    """Require independently authenticated execution evidence for exact artifacts.

    The caller supplies a trusted verifier and policy; neither is inferred from
    the evidence. This does not run a prover or establish semantic correctness.
    """
    if evidence is None or bundle is None:
        return ProverAssessment(obligation_id, ("missing evidence or bundle",), False)
    errors = []
    if evidence.obligation_id != obligation_id or bundle.obligation_id != obligation_id:
        errors.append("obligation mismatch")
    if evidence.statement != bundle.statement:
        errors.append("execution statement mismatch")
    errors.extend(evaluate_attestation(evidence.statement, evidence.attestation,
        authenticate=authenticate, policy=policy,
        candidate_digest=sha256(bundle.candidate).hexdigest(),
        theorem_digest=sha256(bundle.theorem).hexdigest(),
        producer_environment=producer_environment,
        expected_result_digest=sha256(bundle.result).hexdigest()))
    return ProverAssessment(obligation_id, tuple(errors), not errors)


@dataclass(frozen=True)
class ProverEvidenceGraph:
    correspondence: object
    assessments: tuple[ProverAssessment, ...]
    review_ready: bool
    proof_validity: str = "NOT_ASSESSED"


def assess_prover_evidence_graph(items, root, reviews, statements, bundles,
        trusted_assumptions, correspondences, execution_bindings, evidence,
        *, policy, producer_environment, authenticate):
    """Require independent evidence for every reachable correspondence."""
    graph = assess_execution_correspondence_graph(items, root, reviews,
        statements, bundles, trusted_assumptions, correspondences, execution_bindings)
    assessments = tuple(assess_prover_evidence(evidence.get(x.obligation_id),
        bundles.get(x.obligation_id), obligation_id=x.obligation_id, policy=policy,
        producer_environment=producer_environment, authenticate=authenticate)
        for x in graph.executions)
    return ProverEvidenceGraph(graph, assessments, graph.review_ready and
        bool(assessments) and all(a.accepted for a in assessments))
