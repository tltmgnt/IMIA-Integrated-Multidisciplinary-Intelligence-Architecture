"""G8 semantic translation certificates for coefficient lists to Lean polynomials.

The certificate binds a source representation to its target interpretation and
formal preservation theorem. It is an artifact/provenance check, not a proof
that two arbitrary inputs denote the same polynomial.
"""
import hashlib
import json
import re

from imia.canonical_polynomial_coefficients import normalize_coefficients

SCHEMA = "imia.g8-semantic-translation.v1"
TRANSLATION = "IMIA.imiaListPolynomial"
PRESERVATION = "IMIA.eval_imiaListPolynomial"
REFLECTION = "IMIA.finiteList_integer_semantics_iff"


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def build_translation_certificate(coefficients, *, source_id, source_sha256):
    if not isinstance(source_id, str) or not source_id.strip():
        raise ValueError("source representation identity required")
    if not isinstance(source_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", source_sha256):
        raise ValueError("source SHA-256 required")
    normalized = normalize_coefficients(coefficients)
    payload = {
        "schema": SCHEMA,
        "source": {
            "id": source_id,
            "representation": "finite integer coefficient list",
            "coefficient_order": "ascending; constant term first",
            "normalized_coefficients": normalized,
            "sha256": source_sha256,
        },
        "target": {
            "representation": "Lean Polynomial Int",
            "translation": TRANSLATION,
            "domain": "Int",
        },
        "preservation": {
            "evaluation_theorem": PRESERVATION,
            "semantic_reflection_theorem": REFLECTION,
            "statement": "∀ x : Int, eval(translate(coefficients), x) = horner(coefficients, x)",
            "finite_sample_is_proof": False,
        },
        "review_state": "FORMAL_THEOREM_REFERENCE_RECORDED",
        "candidate_equivalence": "NOT_ESTABLISHED",
        "proof_validity": "NOT_ASSESSED",
        "limitations": [
            "The Lean evaluation theorem proves semantics preservation for each list.",
            "The reflection theorem requires universal pointwise equality to compare two lists.",
            "This certificate does not itself execute Lean or prove candidate equality.",
            "Normalization is a deterministic Python serialization convention.",
        ],
    }
    raw = _canonical(payload)
    return {"payload": payload, "sha256": hashlib.sha256(raw.encode()).hexdigest()}


def verify_translation_certificate(certificate):
    if not isinstance(certificate, dict) or set(certificate) != {"payload", "sha256"}:
        raise ValueError("invalid certificate envelope")
    payload = certificate["payload"]
    if not isinstance(payload, dict) or payload.get("schema") != SCHEMA:
        raise ValueError("unsupported certificate schema")
    expected = hashlib.sha256(_canonical(payload).encode()).hexdigest()
    return {
        "integrity_matches": expected == certificate["sha256"],
        "proof_validity": "NOT_ASSESSED",
        "candidate_equivalence": "NOT_ESTABLISHED",
    }
