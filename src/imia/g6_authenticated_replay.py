"""Combine artifact integrity replay and candidate dependency binding.

Caller supplies trusted expectations, policy and authenticator. No proof promotion.
"""
from imia.lean_artifact_replay import replay_capture
from imia.recursive_dependencies import bind_candidate, digest
from imia.execution_attestation import evaluate_attestation


def execution_binding(capture, record, graph, *, source_digest, project_digest,
                      toolchain_digest, manifest_digest):
    replay = replay_capture(capture, source_digest=source_digest,
                            project_digest=project_digest, toolchain_digest=toolchain_digest,
                            manifest_digest=manifest_digest)
    if not replay["accepted"]:
        raise ValueError("artifact replay failed")
    binding = bind_candidate(record, graph)
    if record["payload"]["source_sha256"] != source_digest:
        raise ValueError("candidate source mismatch")
    payload = {"schema": "imia.g6.execution-binding.v1",
               "manifest_sha256": manifest_digest,
               "candidate_binding_sha256": binding["sha256"],
               "candidate_id": binding["payload"]["candidate_id"],
               "root": binding["payload"]["root"],
               "proof_validity": "NOT_ASSESSED"}
    return {"payload": payload, "sha256": digest(payload)}


def evaluate_authenticated_replay(capture, record, graph, statement, attestation, *,
                                  source_digest, project_digest, toolchain_digest,
                                  manifest_digest, authenticate, policy, candidate_digest,
                                  theorem_digest, producer_environment):
    try:
        binding = execution_binding(capture, record, graph, source_digest=source_digest,
                                    project_digest=project_digest, toolchain_digest=toolchain_digest,
                                    manifest_digest=manifest_digest)
        if record["sha256"] != candidate_digest:
            raise ValueError("candidate record identity mismatch")
        errors = evaluate_attestation(statement, attestation, authenticate=authenticate,
            policy=policy, candidate_digest=candidate_digest, theorem_digest=theorem_digest,
            producer_environment=producer_environment, expected_result_digest=binding["sha256"])
    except (ValueError, KeyError, TypeError) as exc:
        return {"accepted": False, "errors": ("invalid evidence: " + str(exc),),
                "proof_validity": "NOT_ASSESSED"}
    return {"accepted": not errors, "errors": errors,
            "binding_sha256": binding["sha256"], "proof_validity": "NOT_ASSESSED"}
