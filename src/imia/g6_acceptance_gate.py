"""Conservative advisory gate for candidate-specific proof acceptance."""
import re
from imia.g6_candidate_execution import verify_candidate_record
from imia.proof_registry import ProofRegistry


def assess_acceptance(registry: ProofRegistry, execution_id: str,
                      review_id: str, *, allowed_axioms: frozenset[str] = frozenset()) -> dict:
    """Assess recorded evidence, not authenticate reviewers or mutate claim state.

    A positive result is conditional on trusted execution and review records.
    """
    reasons = []
    if registry.validate():
        return {"eligible": False, "reasons": ["invalid registry"], "claim_promoted": False}
    check = next((x for x in registry.formal_checks if x.id == execution_id), None)
    review = next((x for x in registry.traceability_reviews if x.id == review_id), None)
    if check is None:
        reasons.append("missing execution")
    if review is None:
        reasons.append("missing independent review")
    if check is not None:
        if check.formal_check_status != "FORMAL_CHECK_PASSED":
            reasons.append("execution did not pass")
        try:
            integrity = verify_candidate_record(check.record)
            p = check.record["payload"]
            claim = next(c for c in registry.claims if c.id == check.claim_id)
            if (not integrity["matches"] or check.id != "g6-" + check.record["sha256"]
                or p["status"] != "LEAN_ACCEPTED" or p["target_claim_id"] != claim.id
                or p["proposition"] != claim.statement or p["theorem_name"] != check.theorem_name
                or p["source_sha256"] != check.artifact_sha256 or p["return_code"] != 0):
                reasons.append("execution identity or result mismatch")
            line = p["tool_output"].get("axiom_report_line") or ""
            match = re.fullmatch(r"'" + re.escape(check.theorem_name) + r"' depends on axioms: \\[([^\\]]*)\\]", line)
            if not match:
                reasons.append("missing or unrecognized axiom report")
            else:
                axioms = {s.strip() for s in match.group(1).split(",") if s.strip()}
                if not axioms.issubset(allowed_axioms):
                    reasons.append("unapproved axiom dependencies")
        except (KeyError, TypeError, ValueError, StopIteration):
            reasons.append("invalid execution record")
    if review is not None:
        if check is None or review.formal_check_id != execution_id or review.claim_id != check.claim_id:
            reasons.append("review identity mismatch")
        if review.decision != "APPROVED" or not review.statement_match or not review.mapping_rationale.strip():
            reasons.append("theorem correspondence not approved")
        if check is not None:
            p = check.record.get("payload", {})
            if review.reviewer == p.get("reviewer"):
                reasons.append("reviewer not independent of specification reviewer")
        active = {a.id for a in registry.assumptions if a.status == "ACTIVE"}
        if not set(review.assumption_ids).issubset(active):
            reasons.append("review references inactive assumptions")
    return {"eligible": not reasons, "reasons": reasons, "claim_promoted": False,
            "limitations": ["Recorded identities and reviews are not authenticated.",
                            "Axiom report and semantic review must be independently trusted.",
                            "Eligibility is not a proof of a Millennium Problem."]}
