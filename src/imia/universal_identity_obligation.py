"""Universal-domain identity proof obligations for G7.

Finite evaluations are diagnostic evidence only. This module records the
universal quantifier and the Lean theorem needed for a formal conclusion;
it never promotes sampled equality to universal equality.
"""
from dataclasses import dataclass
import hashlib
import json
import re

THEOREM = "IMIA.integer_polynomial_semantic_equivalence"
DOMAIN = "Int"
SCHEMA = "imia.universal-identity-obligation.v1"


@dataclass(frozen=True)
class UniversalIdentityObligation:
    obligation_id: str
    left_coefficients: tuple[int, ...]
    right_coefficients: tuple[int, ...]
    domain: str
    theorem_ref: str
    quantifier: str
    source_sha256: str
    finite_diagnostics: tuple[tuple[int, int, int], ...] = ()


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def build_report(item: UniversalIdentityObligation) -> dict:
    """Validate a well-scoped obligation and emit a non-proof report."""
    if not item.obligation_id.strip():
        raise ValueError("obligation identity required")
    if item.domain != DOMAIN or item.theorem_ref != THEOREM:
        raise ValueError("unsupported domain or theorem reference")
    if item.quantifier != "forall":
        raise ValueError("universal quantifier required")
    if not re.fullmatch(r"[0-9a-f]{64}", item.source_sha256):
        raise ValueError("source SHA-256 required")
    for coeffs in (item.left_coefficients, item.right_coefficients):
        if any(type(c) is not int for c in coeffs):
            raise ValueError("integer coefficients required")
    diagnostics = []
    for point, left_value, right_value in item.finite_diagnostics:
        if any(type(v) is not int for v in (point, left_value, right_value)):
            raise ValueError("diagnostic evaluations must be integers")
        diagnostics.append({
            "point": point, "left_value": left_value, "right_value": right_value,
            "agree": left_value == right_value,
        })
    payload = {
        "schema": SCHEMA,
        "obligation_id": item.obligation_id,
        "domain": item.domain,
        "quantifier": "forall x : Int",
        "theorem_ref": item.theorem_ref,
        "source_sha256": item.source_sha256,
        "left_coefficients": list(item.left_coefficients),
        "right_coefficients": list(item.right_coefficients),
        "finite_diagnostics": diagnostics,
        "finite_diagnostics_all_agree": all(x["agree"] for x in diagnostics),
        "finite_diagnostics_are_proof": False,
        "formal_status": "LEAN_REPLAY_REQUIRED",
        "proof_validity": "NOT_ESTABLISHED_BY_THIS_REPORT",
        "required_formal_statement": (
            "∀ x : Int, left.eval x = right.eval x; "
            "then apply IMIA.integer_polynomial_semantic_equivalence"
        ),
        "limitations": [
            "A finite set of matching evaluations does not establish the universal premise.",
            "The referenced Lean theorem is a general polynomial extensionality result, "
            "not a proof of this particular candidate equality.",
            "Candidate-specific equality requires a Lean derivation of the universal premise."
        ],
    }
    raw = _canonical(payload)
    return {"payload": payload, "sha256": hashlib.sha256(raw.encode()).hexdigest()}


def verify_report(report: dict) -> bool:
    """Verify report integrity only; this does not verify any mathematical claim."""
    if not isinstance(report, dict) or set(report) != {"payload", "sha256"}:
        raise ValueError("invalid report envelope")
    payload = report["payload"]
    if not isinstance(payload, dict) or payload.get("schema") != SCHEMA:
        raise ValueError("unsupported report schema")
    expected = hashlib.sha256(_canonical(payload).encode()).hexdigest()
    return expected == report["sha256"]
