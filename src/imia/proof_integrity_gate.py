"""Conservative formal-proof integrity and final-review readiness gate.

This module assesses certificate-bound formal evidence without changing proof
registry state. ELIGIBLE_FOR_FINAL_REVIEW is not a theorem-proved assertion.
"""
from dataclasses import dataclass
from typing import Iterable

from .proof_certificate import ProofCertificate, validate_proof_certificate
from .execution_evidence_registry import ExecutionEvidenceRegistry
from .independent_proof_verification import VerificationAttestation
from .proof_registry import ProofRegistry


@dataclass(frozen=True)
class ProofIntegrityAssessment:
    certificate_id: str
    claim_id: str
    decision: str
    reasons: tuple[str, ...]
    formal_check_id: str
    traceability_review_id: str
    audited_axioms: tuple[str, ...]
    accounted_assumptions: tuple[str, ...]
    unresolved_dependencies: tuple[str, ...]
    proof_validity: str = "NOT_VERIFIED"
    claim_state_mutated: bool = False


def _dependency_cycle(registry: ProofRegistry) -> bool:
    graph = {}
    nodes = set()
    for edge in registry.dependencies:
        graph.setdefault(edge.prerequisite_id, []).append(edge.dependent_id)
        nodes.update((edge.prerequisite_id, edge.dependent_id))
    visiting, visited = set(), set()

    def visit(node):
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for child in graph.get(node, ()):
            if visit(child):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    return any(visit(node) for node in sorted(nodes) if node not in visited)


def assess_formal_proof_integrity(
    certificate: ProofCertificate,
    execution_registry: ExecutionEvidenceRegistry,
    proof_registry: ProofRegistry,
    artifact: bytes,
    attestations: Iterable[VerificationAttestation],
    allowed_axioms: Iterable[str] = (),
) -> ProofIntegrityAssessment:
    """Assess certificate-bound formal integrity; never mutates either registry.

    A matching FormalCheckEvidence.record must explicitly contain:
      certificate_sha256, execution_result_sha256, statement_sha256,
      source_sha256, axiom_audit_complete=True,
      reachable_obligations_audited=True, dependency_graph_complete=True,
      unresolved_dependencies=[], audited_axioms=[...].
    """
    if not isinstance(proof_registry, ProofRegistry):
        raise ValueError("proof_registry must be ProofRegistry")
    if not isinstance(certificate, ProofCertificate):
        raise ValueError("certificate must be ProofCertificate")
    errors = proof_registry.validate()
    if errors:
        return ProofIntegrityAssessment(
            certificate.certificate_id, certificate.claim_id, "BLOCKED",
            tuple("Invalid proof registry: " + item for item in errors),
            "", "", (), (), (),
        )
    claims = {item.id: item for item in proof_registry.claims}
    claim = claims.get(certificate.claim_id)
    if claim is None:
        return ProofIntegrityAssessment(
            certificate.certificate_id, certificate.claim_id, "BLOCKED",
            ("Certificate claim is absent from proof registry.",), "", "", (), (), (),
        )
    if claim.statement != certificate.theorem_statement:
        return ProofIntegrityAssessment(
            certificate.certificate_id, certificate.claim_id, "BLOCKED",
            ("Certificate theorem statement does not exactly match registered claim.",),
            "", "", (), (), (),
        )
    reasons = []
    try:
        validate_proof_certificate(
            certificate, execution_registry, artifact, tuple(attestations),
            allowed_axioms=allowed_axioms,
        )
    except (ValueError, TypeError) as exc:
        reasons.append("Certificate/evidence validation failed: " + str(exc))

    checks = [
        item for item in proof_registry.formal_checks
        if item.claim_id == certificate.claim_id
        and item.theorem_name == certificate.theorem_name
        and item.artifact_sha256 == certificate.artifact_sha256
        and item.formal_check_status == "FORMAL_CHECK_PASSED"
    ]
    matching_check = None
    required_keys = {
        "certificate_sha256": certificate.result_sha256,
        "execution_result_sha256": certificate.execution_result_sha256,
        "statement_sha256": certificate.statement_sha256,
        "source_sha256": certificate.source_sha256,
    }
    for check in checks:
        record = check.record
        if not isinstance(record, dict):
            continue
        if all(record.get(key) == value for key, value in required_keys.items()):
            matching_check = check
            break
    if matching_check is None:
        reasons.append("No passed formal check binds the exact certificate, execution, statement, source, theorem and claim.")
        record = {}
    else:
        record = matching_check.record
        if record.get("axiom_audit_complete") is not True:
            reasons.append("Theorem-specific axiom audit is absent or incomplete.")
        if record.get("reachable_obligations_audited") is not True:
            reasons.append("Not every reachable proof obligation is attested as audited.")
        if record.get("dependency_graph_complete") is not True:
            reasons.append("Formal dependency graph completeness is not attested.")
        if record.get("unresolved_dependencies") != []:
            reasons.append("Unresolved proof dependencies remain.")
    audited = record.get("audited_axioms", [])
    if not isinstance(audited, (list, tuple)) or any(
        not isinstance(item, str) or not item.strip() for item in audited
    ):
        reasons.append("Audited axiom inventory is missing or malformed.")
        audited = []
    elif len(set(audited)) != len(audited):
        reasons.append("Audited axiom inventory contains duplicates.")
    else:
        unexpected = sorted(set(audited) - set(allowed_axioms))
        if unexpected:
            reasons.append("Formal check uses unapproved axioms: " + ", ".join(unexpected))

    reviews = [
        item for item in proof_registry.traceability_reviews
        if item.claim_id == certificate.claim_id
        and item.formal_check_id == (matching_check.id if matching_check else "")
    ]
    approved = [
        item for item in reviews
        if item.decision == "APPROVED"
        and item.statement_match is True
        and item.artifact_sha256 == certificate.artifact_sha256
        and bool(item.reviewer.strip())
        and bool(item.review_record_id.strip())
        and bool(item.mapping_rationale.strip())
    ]
    review = approved[-1] if approved else None
    if review is None:
        reasons.append("No approved theorem-to-claim traceability review matches the formal check and exact artifact.")

    assumption_ids = {item.id for item in proof_registry.assumptions}
    accounted = set(review.assumption_ids) if review else set()
    if accounted != assumption_ids:
        reasons.append("Traceability review does not account for every registered assumption.")
    assumptions_by_id = {item.id: item for item in proof_registry.assumptions}
    blocked_assumptions = sorted(
        item_id for item_id in accounted
        if item_id in assumptions_by_id
        and assumptions_by_id[item_id].status in {"CHALLENGED", "REJECTED"}
    )
    if blocked_assumptions:
        reasons.append("Challenged or rejected assumptions remain: " + ", ".join(blocked_assumptions))
    unresolved = tuple(sorted(
        item.id for item in proof_registry.assumptions
        if item.status in {"CHALLENGED", "REJECTED"}
    ))
    if _dependency_cycle(proof_registry):
        reasons.append("Proof dependency graph contains a cycle.")
    if claim.status in {"REJECTED", "INCONCLUSIVE"}:
        reasons.append("Registered claim state is not eligible for final review: " + claim.status)

    decision = "BLOCKED" if reasons else "ELIGIBLE_FOR_FINAL_REVIEW"
    return ProofIntegrityAssessment(
        certificate_id=certificate.certificate_id,
        claim_id=certificate.claim_id,
        decision=decision,
        reasons=tuple(reasons) if reasons else (
            "Certificate, formal-check, axiom, dependency, assumption, and traceability policies satisfied; independent final review remains required.",
        ),
        formal_check_id=matching_check.id if matching_check else "",
        traceability_review_id=review.id if review else "",
        audited_axioms=tuple(sorted(set(audited))),
        accounted_assumptions=tuple(sorted(accounted)),
        unresolved_dependencies=unresolved,
        proof_validity="NOT_VERIFIED",
        claim_state_mutated=False,
    )
