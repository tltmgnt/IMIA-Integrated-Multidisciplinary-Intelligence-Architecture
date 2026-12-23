"""Resolve M64 cross-domain mapping evidence IDs against the native registry.

Resolution confirms record existence and metadata integrity only. It does not
authenticate the source or establish that the evidence supports the mapping.
"""
from __future__ import annotations

from typing import Any

from imia.cross_domain_correspondence import assess_mapping, canonical_digest


SCHEMA = "imia.cross-domain-evidence-resolution.v1"


def assess_mapping_evidence(mapping: Any, registry: Any) -> dict[str, Any]:
    """Resolve every declared evidence reference or block the mapping."""
    assessment = assess_mapping(mapping)
    if assessment["status"] != "PROPOSED":
        return {
            "schema": SCHEMA,
            "status": "BLOCKED",
            "mapping": assessment,
            "resolved_evidence": [],
            "errors": ["mapping must pass M64 structural validation before evidence resolution"],
            "evidence_support_established": False,
            "source_authenticity_established": False,
        }

    refs = mapping["evidence_refs"]
    errors: list[str] = []
    resolved: list[dict[str, str]] = []
    if len(set(refs)) != len(refs):
        errors.append("evidence_refs must not contain duplicate identifiers")

    for evidence_id in refs:
        try:
            record = registry.resolve_evidence(evidence_id)
        except (KeyError, TypeError, AttributeError) as exc:
            errors.append(f"unresolved evidence reference {evidence_id}: {exc}")
            continue
        try:
            record_errors = record.validate()
            digest = record.digest()
        except (AttributeError, TypeError, ValueError) as exc:
            errors.append(f"invalid evidence record {evidence_id}: {exc}")
            continue
        if record_errors:
            errors.extend(f"evidence {evidence_id}: {issue}" for issue in record_errors)
            continue
        resolved.append({
            "evidence_id": evidence_id,
            "source_id": record.source_id,
            "locator": record.locator,
            "evidence_type": record.evidence_type,
            "record_digest": digest,
        })

    if errors:
        status = "BLOCKED"
        snapshot_digest = None
    else:
        status = "PROPOSED"
        snapshot_digest = canonical_digest(resolved)

    return {
        "schema": SCHEMA,
        "status": status,
        "mapping": assessment,
        "resolved_evidence": resolved,
        "evidence_snapshot_digest": snapshot_digest,
        "errors": errors,
        "evidence_support_established": False,
        "source_authenticity_established": False,
        "limitations": [
            "Resolution proves only that registry records exist and pass their native metadata checks.",
            "A record digest detects changes relative to the captured record; it does not authenticate the publisher.",
            "The evidence-to-mapping relevance and entailment remain for domain-expert review.",
            "This assessment does not promote a scientific claim or establish a theorem.",
        ],
    }
