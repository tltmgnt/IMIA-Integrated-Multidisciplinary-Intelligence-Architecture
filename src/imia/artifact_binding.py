"""Bind recorded mathematical execution metadata to supplied artifact bytes.

Digest agreement is not authentication, semantic equivalence, or proof validity.
The caller must independently establish artifact origin and execution provenance.
"""
from dataclasses import dataclass
from hashlib import sha256
from .execution_attestation import ExecutionStatement
from .execution_assessment import assess_execution
from .integrated_assessment import BoundExecution
from .statement_correspondence import StatementStructure
from .whole_proof_assessment import assess_whole_proof


@dataclass(frozen=True)
class ArtifactBundle:
    obligation_id: str
    source: bytes
    candidate: bytes
    theorem: bytes
    result: bytes
    formal: StatementStructure
    statement: ExecutionStatement


@dataclass(frozen=True)
class ArtifactAssessment:
    obligation_id: str
    errors: tuple[str, ...]
    binding_consistent: bool
    proof_validity: str = "NOT_ASSESSED"


def assess_artifacts(bundle: ArtifactBundle, *, obligation_id: str,
                     source_sha256: str, formal: StatementStructure,
                     trusted_assumptions: frozenset[str]) -> ArtifactAssessment:
    """Check bytes against the current obligation and execution record."""
    errors = []
    if bundle.obligation_id != obligation_id:
        errors.append("obligation mismatch")
    if sha256(bundle.source).hexdigest() != source_sha256:
        errors.append("source artifact mismatch")
    if bundle.formal != formal:
        errors.append("formal representation mismatch")
    # The theorem bytes are checked against the execution record; the caller
    # must establish that these bytes encode the formal representation.
    execution = assess_execution(bundle.statement,
        candidate_digest=sha256(bundle.candidate).hexdigest(),
        theorem_digest=sha256(bundle.theorem).hexdigest(),
        result_digest=sha256(bundle.result).hexdigest(),
        trusted_assumptions=trusted_assumptions)
    errors.extend(execution.errors)
    return ArtifactAssessment(obligation_id, tuple(errors), not errors)


@dataclass(frozen=True)
class ArtifactGraphAssessment:
    whole_proof: object
    artifact_statuses: tuple[tuple[str, str], ...]
    errors: tuple[str, ...]
    review_ready: bool
    proof_validity: str = "NOT_ASSESSED"


def assess_artifact_graph(items, root, reviews, statements, bundles,
                          trusted_assumptions):
    """Require artifact consistency for every reachable obligation.

    Extra bundles are ignored. Missing or inconsistent bundles block readiness.
    """
    by_id = {item.id: item for item in items}
    executions = {}
    statuses, errors = [], []
    # Reuse graph traversal and validation, including cycle detection.
    initial = assess_whole_proof(items, root, reviews, statements, {})
    if initial.errors:
        return ArtifactGraphAssessment(initial, (), initial.errors, False)
    for key, _ in initial.execution_statuses:
        bundle = bundles.get(key)
        pair = statements.get(key)
        if bundle is None or pair is None:
            statuses.append((key, "MISSING"))
            errors.append(key + ": missing artifact bundle or statements")
            continue
        assessment = assess_artifacts(bundle, obligation_id=key,
            source_sha256=by_id[key].source_sha256, formal=pair[1],
            trusted_assumptions=trusted_assumptions)
        if not assessment.binding_consistent:
            statuses.append((key, "INCONSISTENT"))
            errors.extend(key + ": " + e for e in assessment.errors)
            continue
        statuses.append((key, "CONSISTENT"))
        execution = assess_execution(bundle.statement,
            candidate_digest=sha256(bundle.candidate).hexdigest(),
            theorem_digest=sha256(bundle.theorem).hexdigest(),
            result_digest=sha256(bundle.result).hexdigest(),
            trusted_assumptions=trusted_assumptions)
        executions[key] = BoundExecution(key, by_id[key].source_sha256,
                                          pair[1], execution)
    whole = assess_whole_proof(items, root, reviews, statements, executions)
    return ArtifactGraphAssessment(whole, tuple(statuses), tuple(errors),
                                   whole.review_ready and not errors)
