"""P vs NP evidence-record validation; validation never promotes mathematical claims."""
from __future__ import annotations

from hashlib import sha256
from typing import Any, Mapping


def _sha256_text(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


def validate_pnp_evidence_record(
    record: Mapping[str, Any],
    schema: Mapping[str, Any],
    claim_register: Mapping[str, Any],
    millennium_workspace: Mapping[str, Any],
    *,
    existing_evidence_ids: set[str] | None = None,
    artifact_bytes: Mapping[str, bytes] | None = None,
) -> list[str]:
    """Return deterministic validation errors without mutating any registry.

    JSON Schema validation checks record shape. Cross-registry checks bind the
    exact claim text and optional obligation to existing P vs NP records.
    Artifact bytes are verified when supplied; a URI alone is not fetched.
    """
    errors: list[str] = []

    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:  # pragma: no cover - exercised in dependency-light installs
        raise RuntimeError(
            "Install the 'annotation-test' optional dependencies to validate P vs NP records"
        ) from exc

    schema_errors = sorted(
        Draft202012Validator(schema).iter_errors(dict(record)),
        key=lambda error: (list(error.absolute_path), error.message),
    )
    for error in schema_errors:
        location = ".".join(str(part) for part in error.absolute_path) or "$"
        errors.append(f"schema validation at {location}: {error.message}")

    evidence_id = record.get("evidence_id")
    if isinstance(evidence_id, str) and existing_evidence_ids and evidence_id in existing_evidence_ids:
        errors.append(f"duplicate evidence_id: {evidence_id}")

    claim_id = record.get("claim_id")
    claim_statement = record.get("claim_statement")
    claims = claim_register.get("claims", [])
    claim_map = {
        item.get("id"): item for item in claims
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    claim = claim_map.get(claim_id) if isinstance(claim_id, str) else None
    if claim is None:
        errors.append(f"unknown P vs NP claim_id: {claim_id}")
    elif claim_statement != claim.get("statement"):
        errors.append("claim_statement does not exactly match the registered claim")

    if isinstance(claim_statement, str):
        expected_digest = _sha256_text(claim_statement)
        if record.get("claim_statement_sha256") != expected_digest:
            errors.append("claim_statement_sha256 mismatch")

    obligation_id = record.get("obligation_id")
    if obligation_id is not None:
        obligations = millennium_workspace.get("obligations", [])
        obligation_map = {
            item.get("id"): item for item in obligations
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        }
        obligation = obligation_map.get(obligation_id)
        if obligation is None:
            errors.append(f"unknown Millennium workspace obligation_id: {obligation_id}")
        elif claim_statement != obligation.get("statement"):
            errors.append("claim_statement does not exactly match the linked obligation")

    provenance = record.get("provenance")
    if isinstance(provenance, dict):
        artifact_uri = provenance.get("artifact_uri")
        expected_artifact_digest = provenance.get("artifact_sha256")
        if artifact_bytes is not None and artifact_uri in artifact_bytes:
            actual_digest = sha256(artifact_bytes[artifact_uri]).hexdigest()
            if expected_artifact_digest != actual_digest:
                errors.append("provenance artifact_sha256 mismatch")
        elif artifact_bytes is not None and artifact_uri not in artifact_bytes:
            errors.append(f"artifact bytes not supplied for verification: {artifact_uri}")

    # Deliberately no claim-state mutation or promotion is performed here.
    return errors
