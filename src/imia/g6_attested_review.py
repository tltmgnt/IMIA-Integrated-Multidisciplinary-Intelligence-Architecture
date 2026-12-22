"""Non-promoting G6 review gate for an attested replay record."""
import hashlib
import json
from .g6_candidate_execution import verify_candidate_record
from .execution_attestation import evaluate_attestation

IDENTITY = ("candidate_id", "specification_id", "target_claim_id",
            "theorem_name", "proposition", "source_path", "source_sha256")

def identity_digest(payload):
    values = {key: payload[key] for key in IDENTITY}
    if any(not isinstance(v, str) or not v.strip() for v in values.values()):
        raise ValueError("incomplete candidate identity")
    data = json.dumps(values, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()

def theorem_digest(payload):
    value = payload["proposition"]
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing proposition")
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def evaluate_g6_review(original, replay, statement, attestation, *, authenticate,
                       policy, reviewed_candidate_digest, reviewed_theorem_digest,
                       producer_environment):
    """Evaluate evidence only; caller supplies independently reviewed identities.

    The attestation binds the replay record digest, not a claim of proof validity.
    """
    errors = []
    try:
        for label, record in (("original", original), ("replay", replay)):
            check = verify_candidate_record(record)
            if not check["matches"] or check["status"] != "LEAN_ACCEPTED":
                errors.append(label + " invalid execution")
            p = record["payload"]
            if p.get("return_code") != 0:
                errors.append(label + " unsuccessful execution")
            if identity_digest(p) != reviewed_candidate_digest:
                errors.append(label + " candidate identity mismatch")
            if theorem_digest(p) != reviewed_theorem_digest:
                errors.append(label + " theorem identity mismatch")
        a = original["payload"]["tool_output"]["axiom_report_line"]
        b = replay["payload"]["tool_output"]["axiom_report_line"]
        if not a or a != b:
            errors.append("axiom report mismatch")
        errors.extend(evaluate_attestation(statement, attestation,
            authenticate=authenticate, policy=policy,
            candidate_digest=reviewed_candidate_digest,
            theorem_digest=reviewed_theorem_digest,
            producer_environment=producer_environment,
            expected_result_digest=replay["sha256"]))
    except (KeyError, TypeError, ValueError, AttributeError):
        errors.append("malformed evidence")
    return {"eligible_for_review": not errors, "errors": tuple(errors),
            "claim_promoted": False, "proof_validity": "NOT_ASSESSED"}
