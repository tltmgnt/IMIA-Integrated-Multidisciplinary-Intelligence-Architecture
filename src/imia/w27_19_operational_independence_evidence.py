"""W27.19 signed operational-evidence coverage for witness separation.

This module verifies signatures over evidence *descriptions*. It does not
authenticate reviewer identities, inspect referenced artifacts, or prove that
administrative/hosting/key-custody domains are genuinely independent.
"""
from __future__ import annotations

import base64
import binascii
import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

INDEPENDENCE_EVIDENCE_SCHEMA = "imia.w27-19-operational-independence-evidence.v1"
DEFAULT_REQUIRED_DIMENSIONS = (
    "ownership",
    "administration",
    "hosting",
    "key_custody",
    "retention",
)
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def canonical_attestation_payload(
    *,
    witness_id: str,
    operational_domain: str,
    dimension: str,
    evidence_ref: str,
    evidence_sha256: str,
    reviewer_id: str,
    reviewer_domain: str,
) -> bytes:
    """Return canonical bytes that an evidence reviewer must sign."""
    payload = {
        "schema": INDEPENDENCE_EVIDENCE_SCHEMA,
        "witness_id": witness_id,
        "operational_domain": operational_domain,
        "dimension": dimension,
        "evidence_ref": evidence_ref,
        "evidence_sha256": evidence_sha256,
        "reviewer_id": reviewer_id,
        "reviewer_domain": reviewer_domain,
    }
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("ascii")


def assess_witness_independence_evidence(
    *,
    witnesses: Sequence[Mapping[str, Any]],
    required_dimensions: Sequence[str] = DEFAULT_REQUIRED_DIMENSIONS,
    minimum_distinct_operational_domains: int = 2,
) -> dict[str, Any]:
    """Assess signed evidence coverage without asserting real-world independence.

    Each witness contains witness_id, operational_domain, and attestations.
    Each attestation contains dimension, evidence_ref, evidence_sha256,
    reviewer_id, reviewer_domain, reviewer_public_key, and signature.
    The Ed25519 signature covers canonical_attestation_payload(...).
    """
    if not isinstance(witnesses, Sequence) or isinstance(witnesses, (str, bytes)):
        return _invalid("witnesses must be an ordered sequence")
    if (
        isinstance(minimum_distinct_operational_domains, bool)
        or not isinstance(minimum_distinct_operational_domains, int)
        or minimum_distinct_operational_domains < 1
    ):
        return _invalid("minimum_distinct_operational_domains must be positive")
    dimensions = tuple(required_dimensions)
    if (
        not dimensions
        or any(not isinstance(item, str) or not item.strip() for item in dimensions)
        or len(set(dimensions)) != len(dimensions)
    ):
        return _invalid("required_dimensions must be unique non-empty strings")

    seen_ids: set[str] = set()
    profiles: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for index, witness in enumerate(witnesses):
        if not isinstance(witness, Mapping):
            rejected.append({"index": index, "reason": "witness is not a mapping"})
            continue
        witness_id = witness.get("witness_id")
        domain = witness.get("operational_domain")
        if not isinstance(witness_id, str) or not witness_id.strip():
            rejected.append({"index": index, "reason": "missing witness_id"})
            continue
        if witness_id in seen_ids:
            return _invalid(f"duplicate witness_id: {witness_id}")
        seen_ids.add(witness_id)
        if not isinstance(domain, str) or not domain.strip():
            rejected.append({"witness_id": witness_id, "reason": "missing operational_domain"})
            continue

        attestations = witness.get("attestations", [])
        if not isinstance(attestations, Sequence) or isinstance(attestations, (str, bytes)):
            rejected.append({"witness_id": witness_id, "reason": "attestations must be a sequence"})
            continue

        verified: dict[str, list[dict[str, str]]] = {dimension: [] for dimension in dimensions}
        invalid_records: list[dict[str, str]] = []
        for record_index, record in enumerate(attestations):
            if not isinstance(record, Mapping):
                invalid_records.append({"record": str(record_index), "reason": "not a mapping"})
                continue
            dimension = record.get("dimension")
            fields = (
                record.get("evidence_ref"),
                record.get("evidence_sha256"),
                record.get("reviewer_id"),
                record.get("reviewer_domain"),
            )
            if not isinstance(dimension, str) or dimension not in verified:
                invalid_records.append({"record": str(record_index), "reason": "unsupported dimension"})
                continue
            if any(not isinstance(value, str) or not value.strip() for value in fields):
                invalid_records.append({"record": str(record_index), "reason": "missing attestation field"})
                continue
            evidence_ref, evidence_sha256, reviewer_id, reviewer_domain = fields
            if not _SHA256_RE.fullmatch(evidence_sha256):
                invalid_records.append({"record": str(record_index), "reason": "invalid evidence SHA-256"})
                continue
            key = record.get("reviewer_public_key")
            signature = record.get("signature")
            if not isinstance(key, Ed25519PublicKey):
                invalid_records.append({"record": str(record_index), "reason": "reviewer key must be Ed25519"})
                continue
            if not isinstance(signature, str):
                invalid_records.append({"record": str(record_index), "reason": "signature must be base64"})
                continue
            try:
                signature_bytes = base64.b64decode(signature, validate=True)
                payload = canonical_attestation_payload(
                    witness_id=witness_id,
                    operational_domain=domain,
                    dimension=dimension,
                    evidence_ref=evidence_ref,
                    evidence_sha256=evidence_sha256,
                    reviewer_id=reviewer_id,
                    reviewer_domain=reviewer_domain,
                )
                key.verify(signature_bytes, payload)
            except (InvalidSignature, ValueError, TypeError, binascii.Error):
                invalid_records.append({"record": str(record_index), "reason": "invalid attestation signature"})
                continue
            verified[dimension].append({
                "evidence_ref": evidence_ref,
                "evidence_sha256": evidence_sha256,
                "reviewer_id": reviewer_id,
                "reviewer_domain": reviewer_domain,
            })

        missing = [dimension for dimension, records in verified.items() if not records]
        profiles.append({
            "witness_id": witness_id,
            "operational_domain": domain,
            "covered_dimensions": sorted(dimension for dimension, records in verified.items() if records),
            "missing_dimensions": missing,
            "verified_attestation_count": sum(len(records) for records in verified.values()),
            "verified_attestations": [
                {"dimension": dimension, **record}
                for dimension, records in verified.items()
                for record in records
            ],
            "invalid_attestations": invalid_records,
            "evidence_complete": not missing,
        })

    complete = [profile for profile in profiles if profile["evidence_complete"]]
    distinct_domains = sorted({profile["operational_domain"] for profile in complete})
    enough_domains = len(distinct_domains) >= minimum_distinct_operational_domains
    enough_profiles = len(complete) >= minimum_distinct_operational_domains
    valid = enough_domains and enough_profiles and not rejected
    return {
        "schema": INDEPENDENCE_EVIDENCE_SCHEMA,
        "valid": valid,
        "errors": [] if valid else ["insufficient complete signed evidence or distinct operational domains"],
        "quorum_reached": valid,
        "required_dimensions": list(dimensions),
        "minimum_distinct_operational_domains": minimum_distinct_operational_domains,
        "complete_witness_count": len(complete),
        "distinct_claimed_operational_domains": distinct_domains,
        "witness_profiles": profiles,
        "rejected_witnesses": rejected,
        "evidence_references_content_verified": False,
        "reviewer_identity_authenticated": False,
        "operational_domain_independence_established": False,
        "key_custody_independence_established": False,
        "trusted_time_established": False,
        "scientific_truth_established": False,
    }


def _invalid(*errors: str) -> dict[str, Any]:
    return {
        "schema": INDEPENDENCE_EVIDENCE_SCHEMA,
        "valid": False,
        "errors": list(errors),
        "quorum_reached": False,
        "evidence_references_content_verified": False,
        "reviewer_identity_authenticated": False,
        "operational_domain_independence_established": False,
        "key_custody_independence_established": False,
        "trusted_time_established": False,
        "scientific_truth_established": False,
    }
