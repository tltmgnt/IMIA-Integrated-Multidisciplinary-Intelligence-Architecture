"""ISVEE evidence manifest evaluation; metadata checks, not authentication."""
from datetime import datetime, timezone
from .integration_acceptance import digest


def _time(value):
    if not isinstance(value, str):
        raise ValueError("timestamp must be a string")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timestamp must include timezone")
    return dt.astimezone(timezone.utc)


def assess_evidence(manifest, artifact, version, *, now, authorized_reviewers):
    """Check declared evidence and review metadata against a pinned artifact.

    authorized_reviewers is a caller-supplied allowlist, not authentication.
    now must be an aware datetime supplied by the caller.
    """
    errors = []
    result = {"schema": "imia.evidence-assessment/0.1", "status": "BLOCKED",
              "scientific_validation": False, "errors": errors}
    if not isinstance(manifest, dict) or not isinstance(artifact, dict):
        errors.append("manifest and artifact must be objects")
        return result
    if not isinstance(now, datetime) or now.tzinfo is None:
        errors.append("aware evaluation time required")
        return result
    if not isinstance(authorized_reviewers, (set, frozenset)):
        errors.append("explicit reviewer allowlist required")
        return result
    try:
        pin = digest(artifact)
        if manifest.get("artifact_digest") != pin or manifest.get("version") != version:
            errors.append("artifact version or digest mismatch")
        if type(version) is not int or version < 1:
            errors.append("positive integer version required")
        result["artifact_digest"] = pin
        result["version"] = version
        if _time(manifest["expires_at"]) <= now:
            errors.append("evidence expired")
        if _time(manifest["issued_at"]) > now:
            errors.append("evidence not yet effective")
        if _time(manifest["issued_at"]) >= _time(manifest["expires_at"]):
            errors.append("invalid validity interval")
        producer = manifest["producer"]
        if not isinstance(producer, str) or not producer.strip():
            errors.append("producer identity required")
        records = manifest["reproductions"]
        if not isinstance(records, list) or not records:
            errors.append("external reproduction record required")
            records = []
        for record in records:
            if not isinstance(record, dict):
                errors.append("invalid reproduction record")
                continue
            if (not isinstance(record.get("researcher"), str)
                or not record["researcher"].strip()
                or record["researcher"] == producer):
                errors.append("distinct declared researcher required")
            if not isinstance(record.get("institution"), str) or not record["institution"].strip():
                errors.append("institution required")
            if record.get("artifact_digest") != pin or record.get("version") != version:
                errors.append("reproduction pin mismatch")
            if record.get("outcome") != "REPRODUCED":
                errors.append("reproduction not successful")
            if not isinstance(record.get("evidence_uri"), str) or not record["evidence_uri"].strip():
                errors.append("evidence reference required")
            if not isinstance(record.get("evidence_digest"), str) or len(record["evidence_digest"]) != 64:
                errors.append("evidence digest required")
            elif any(c not in "0123456789abcdef" for c in record["evidence_digest"]):
                errors.append("invalid evidence digest")
        review = manifest["review"]
        if not isinstance(review, dict):
            errors.append("review object required")
        else:
            if review.get("reviewer") not in authorized_reviewers:
                errors.append("reviewer not authorized")
            if review.get("decision") != "APPROVE":
                errors.append("review not approved")
            if not isinstance(review.get("rationale"), str) or not review["rationale"].strip():
                errors.append("review rationale required")
            if review.get("artifact_digest") != pin or review.get("version") != version:
                errors.append("review pin mismatch")
            if review.get("evidence_digest") != digest(records):
                errors.append("review does not bind reproduction records")
        if manifest.get("evidence_sufficiency") != "SUFFICIENT":
            errors.append("evidence sufficiency not established")
    except (KeyError, TypeError, ValueError, OverflowError):
        errors.append("malformed evidence manifest")
    if not errors:
        result["status"] = "METADATA_REQUIREMENTS_MET"
    return result
