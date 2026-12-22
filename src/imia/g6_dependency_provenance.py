"""Verify authenticated provenance for a candidate dependency binding.

The caller supplies the trust policy, authenticator and expected identities.
This gate does not execute Lean or independently establish graph completeness.
"""
from imia.recursive_dependencies import bind_candidate
from imia.execution_attestation import evaluate_attestation


def evaluate_dependency_provenance(record, graph, statement, attestation, *,
                                   authenticate, policy, candidate_digest,
                                   theorem_digest, producer_environment):
    """Authenticate the exact replayed binding, not an arbitrary graph digest."""
    try:
        binding = bind_candidate(record, graph)
    except (ValueError, KeyError, TypeError) as exc:
        return {"accepted": False, "errors": ("binding invalid: " + str(exc),),
                "proof_validity": "NOT_ASSESSED"}
    errors = evaluate_attestation(
        statement, attestation, authenticate=authenticate, policy=policy,
        candidate_digest=candidate_digest, theorem_digest=theorem_digest,
        producer_environment=producer_environment,
        expected_result_digest=binding["sha256"])
    if errors:
        return {"accepted": False, "errors": errors, "proof_validity": "NOT_ASSESSED"}
    return {"accepted": True, "errors": (), "binding_sha256": binding["sha256"],
            "reported_graph_complete": graph["payload"]["complete"],
            "proof_validity": "NOT_ASSESSED"}
