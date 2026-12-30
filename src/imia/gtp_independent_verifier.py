"""Read-only audit of a pinned GTP proof artifact and its Lean result."""
from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from typing import Any


def audit_proof_artifact(
    theorem_digest: str, artifact_text: str, verifier_record: Mapping[str, Any],
    *, allowed_axioms: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Check content binding, verifier status, and explicit axiom allow-list."""
    errors: list[str] = []
    if not isinstance(theorem_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", theorem_digest):
        errors.append("invalid theorem digest")
    if not isinstance(artifact_text, str) or not artifact_text.strip():
        errors.append("proof artifact must be non-empty text")
        artifact_text = ""
    if not isinstance(verifier_record, Mapping):
        errors.append("verifier record must be an object")
        verifier_record = {}
    artifact_digest = hashlib.sha256(artifact_text.encode("utf-8")).hexdigest()
    if verifier_record.get("source_sha256") != artifact_digest:
        errors.append("verifier record source digest does not match artifact")
    if verifier_record.get("status") != "LEAN_ACCEPTED":
        errors.append("verifier record is not LEAN_ACCEPTED")
    if verifier_record.get("theorem_contract_sha256") != theorem_digest:
        errors.append("missing or mismatched theorem digest binding")
    if "axioms" not in verifier_record:
        errors.append("verifier record must explicitly provide the axiom inventory")
    reported = verifier_record.get("axioms", [])
    if not isinstance(reported, list) or any(not isinstance(x, str) for x in reported):
        errors.append("axioms must be an array of names")
        reported = []
    unexpected = sorted(set(reported) - set(allowed_axioms))
    if unexpected:
        errors.append("unapproved axioms: " + ", ".join(unexpected))
    return {"schema": "imia.gtp.independent-audit.v1",
            "status": "AUDIT_PASS" if not errors else "AUDIT_REJECTED",
            "theorem_digest": theorem_digest, "artifact_sha256": artifact_digest,
            "reported_axioms": sorted(set(reported)), "allowed_axioms": sorted(set(allowed_axioms)),
            "errors": errors, "claim_promoted": False,
            "independence_note": (
                "Read-only second-pass consistency audit; not an independent Lean kernel."
            )}
