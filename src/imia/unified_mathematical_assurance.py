"""Unified fail-closed controller for claim-scoped mathematical assurance."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from imia.evidence_provenance import verify_provenance_result_fingerprint
from imia.formal_proof_attestation import verify_formal_proof_validation_fingerprint
from imia.independent_mathematical_review import verify_independent_review_fingerprint
from imia.proof_obligation_engine import verify_claim_obligations_fingerprint
from imia.quiver_assurance import verify_dossier_fingerprint

_SCHEMA = "imia.unified-mathematical-assurance.v1"
_HEX = set("0123456789abcdef")

def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value

def _sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def _record(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{name} must be a mapping")
    return value

def _fingerprint(value: Mapping[str, Any], field: str) -> bool:
    digest = value.get(field)
    return isinstance(digest, str) and len(digest) == 64 and all(c in _HEX for c in digest)

def _claim_binding(snapshot: Mapping[str, Any], claim_id: str, statement: str, commit: str) -> bool:
    claim = snapshot.get("claim")
    return isinstance(claim, Mapping) and claim.get("id") == claim_id and claim.get("statement") == statement and snapshot.get("reviewed_commit") == commit

def evaluate_unified_mathematical_assurance(*, claim_id: str, claim_statement: str, source_commit: str, quiver_dossier: Mapping[str, Any] | None, obligation_record: Mapping[str, Any] | None, formal_validation: Mapping[str, Any] | None, independent_review: Mapping[str, Any] | None, provenance_verification: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Evaluate four exact-claim snapshots; hashes detect mutation, not authenticity."""
    claim_id = _text(claim_id, "claim_id")
    claim_statement = _text(claim_statement, "claim_statement")
    source_commit = _text(source_commit, "source_commit")
    statement_sha256 = _sha(claim_statement)
    blockers: list[str] = []
    gates: dict[str, str] = {}
    snapshots = {
        "quiver": quiver_dossier, "obligations": obligation_record,
        "formal": formal_validation, "review": independent_review,
        "provenance": provenance_verification,
    }
    for name, snapshot in snapshots.items():
        if snapshot is None:
            gates[name] = "MISSING"
            blockers.append(f"{name.upper()}_SNAPSHOT_MISSING")
        elif not isinstance(snapshot, Mapping):
            gates[name] = "INVALID"
            blockers.append(f"{name.upper()}_SNAPSHOT_INVALID")
    q = snapshots["quiver"] if isinstance(snapshots["quiver"], Mapping) else {}
    o = snapshots["obligations"] if isinstance(snapshots["obligations"], Mapping) else {}
    f = snapshots["formal"] if isinstance(snapshots["formal"], Mapping) else {}
    r = snapshots["review"] if isinstance(snapshots["review"], Mapping) else {}
    p = snapshots["provenance"] if isinstance(snapshots["provenance"], Mapping) else {}

    if quiver_dossier is not None and isinstance(quiver_dossier, Mapping):
        valid = q.get("schema") == "imia.quiver-assurance-dossier.v1" and verify_dossier_fingerprint(q)
        bound = _claim_binding(q, claim_id, claim_statement, source_commit)
        gates["quiver"] = "PASSED" if valid and bound and q.get("claim_state") == "SUPPORTED_WITHIN_DECLARED_FINITE_SCOPE" else "BLOCKED"
        if not valid: blockers.append("QUIVER_FINGERPRINT_OR_SCHEMA_INVALID")
        if not bound: blockers.append("QUIVER_CLAIM_BINDING_MISMATCH")
        if q.get("claim_state") != "SUPPORTED_WITHIN_DECLARED_FINITE_SCOPE": blockers.append("QUIVER_FINITE_SCOPE_GATE_NOT_PASSED")
    if obligation_record is not None and isinstance(obligation_record, Mapping):
        valid = o.get("schema") == "imia.claim-obligations.v1" and verify_claim_obligations_fingerprint(o)
        bound = _claim_binding(o, claim_id, claim_statement, source_commit)
        gates["obligations"] = (
            "REFUTED" if valid and bound and o.get("claim_state") == "REFUTED"
            else "PASSED" if valid and bound and o.get("claim_state") == "PROOF_REVIEWED" and not o.get("unresolved_obligations")
            else "BLOCKED"
        )
        if not valid: blockers.append("OBLIGATION_FINGERPRINT_OR_SCHEMA_INVALID")
        if not bound: blockers.append("OBLIGATION_CLAIM_BINDING_MISMATCH")
        if o.get("claim_state") == "REFUTED": blockers.append("CLAIM_REFUTED_BY_OBLIGATION_EVIDENCE")
        elif gates["obligations"] != "PASSED": blockers.append("PROOF_OBLIGATIONS_NOT_DISCHARGED_AND_REVIEWED")
    if formal_validation is not None and isinstance(formal_validation, Mapping):
        valid = f.get("schema") == "imia.formal-proof-validation.v1" and verify_formal_proof_validation_fingerprint(f)
        bound = f.get("source_commit") == source_commit and f.get("statement_sha256") == statement_sha256
        gates["formal"] = "PASSED" if valid and bound and f.get("status") == "FORMAL_ARTIFACT_VALIDATED" else "BLOCKED"
        if not valid: blockers.append("FORMAL_FINGERPRINT_OR_SCHEMA_INVALID")
        if not bound: blockers.append("FORMAL_CLAIM_BINDING_MISMATCH")
        if f.get("status") != "FORMAL_ARTIFACT_VALIDATED": blockers.append("FORMAL_ARTIFACT_NOT_VALIDATED")
    if provenance_verification is not None and isinstance(provenance_verification, Mapping):
        valid = p.get("schema") == "imia.evidence-provenance-verification.v1" and verify_provenance_result_fingerprint(p)
        bound = p.get("source_commit") == source_commit
        gates["provenance"] = "PASSED" if valid and bound and p.get("status") == "VERIFIED" and p.get("signature_verified") is True else "BLOCKED"
        if not valid: blockers.append("PROVENANCE_FINGERPRINT_OR_SCHEMA_INVALID")
        if not bound: blockers.append("PROVENANCE_SOURCE_COMMIT_MISMATCH")
        if p.get("status") != "VERIFIED" or p.get("signature_verified") is not True: blockers.append("EVIDENCE_PROVENANCE_NOT_VERIFIED")
    if independent_review is not None and isinstance(independent_review, Mapping):
        valid = r.get("schema") == "imia.independent-review-assessment.v1" and verify_independent_review_fingerprint(r)
        bound = r.get("claim_id") == claim_id and r.get("statement_sha256") == statement_sha256 and r.get("source_commit") == source_commit
        gates["review"] = (
            "REFUTED" if valid and bound and r.get("status") == "REVIEW_REJECTED"
            else "PASSED" if valid and bound and r.get("status") == "REVIEW_ACCEPTED_WITHIN_DECLARED_SCOPE"
            else "BLOCKED"
        )
        if not valid: blockers.append("REVIEW_FINGERPRINT_OR_SCHEMA_INVALID")
        if not bound: blockers.append("REVIEW_CLAIM_BINDING_MISMATCH")
        if r.get("status") == "REVIEW_REJECTED": blockers.append("INDEPENDENT_REVIEW_REJECTED_CLAIM")
        elif r.get("status") != "REVIEW_ACCEPTED_WITHIN_DECLARED_SCOPE": blockers.append("INDEPENDENT_REVIEW_NOT_ACCEPTED")

    if any(value == "REFUTED" for value in gates.values()):
        disposition = "REFUTED"
    elif all(gates.get(key) == "PASSED" for key in ("quiver", "obligations", "formal", "review", "provenance")) and not blockers:
        disposition = "REVIEW_ACCEPTED_WITHIN_DECLARED_SCOPE"
    elif gates.get("quiver") == "PASSED" and gates.get("obligations") in {"PASSED", "BLOCKED"}:
        disposition = "BLOCKED_PENDING_ASSURANCE_GATES"
    else:
        disposition = "BLOCKED"
    payload = {
        "schema": _SCHEMA,
        "claim": {"id": claim_id, "statement": claim_statement, "statement_sha256": statement_sha256},
        "source_commit": source_commit, "gates": gates,
        "disposition": disposition, "blockers": sorted(set(blockers)),
        "interpretation": {
            "finite_computational_support_is_not_a_proof": True,
            "formal_attestation_authenticity_independently_verified": False,
            "reviewer_identity_or_independence_authenticated": False,
            "theorem_truth_established_by_controller": False,
            "acceptance_limited_to_declared_claim_assumptions_and_review_scope": True,
        },
    }
    payload["controller_fingerprint"] = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()
    return payload

def verify_unified_assurance_fingerprint(record: Mapping[str, Any]) -> bool:
    """Verify content integrity only; this does not authenticate provenance."""
    if not isinstance(record, Mapping): return False
    item = dict(record)
    supplied = item.pop("controller_fingerprint", None)
    try:
        expected = hashlib.sha256(json.dumps(item, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()
    except (TypeError, ValueError):
        return False
    return isinstance(supplied, str) and supplied == expected

