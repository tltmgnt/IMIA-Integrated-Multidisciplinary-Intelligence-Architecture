"""W27.18 multi-witness corroboration of independently signed anchor histories.

A quorum proves agreement among configured verification keys. It does not,
by itself, prove that operators, infrastructure, or key custody are independent.
"""
from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from imia.w27_17_checkpoint_recovery import assess_checkpoint_recovery

QUORUM_SCHEMA = "imia.w27-18-independent-anchor-quorum.v1"


def _key_fingerprint(key: Ed25519PublicKey) -> str:
    if not isinstance(key, Ed25519PublicKey):
        raise ValueError("receipt_public_key must be Ed25519")
    raw = key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return hashlib.sha256(raw).hexdigest()


def assess_checkpoint_anchor_quorum(
    *,
    witnesses: Sequence[Mapping[str, Any]],
    threshold: int,
    candidate_tree_head: Mapping[str, Any],
    authority_public_key: Ed25519PublicKey,
    expected_log_id: str,
    expected_anchor_domain_fingerprint: str,
    local_pin: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Require threshold distinct receipt keys to attest one exact checkpoint.

    Each witness entry has witness_id, receipt_public_key, and complete
    anchor_receipts. Every history is verified independently using W27.17.
    Invalid witnesses are reported and excluded; duplicate IDs or signing
    keys fail closed. A quorum with conflicting valid checkpoint digests also
    fails closed rather than selecting a majority fork.
    """
    if not isinstance(witnesses, Sequence) or isinstance(witnesses, (str, bytes)):
        return _invalid("witnesses must be an ordered sequence")
    if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 1:
        return _invalid("threshold must be a positive integer")
    if threshold > len(witnesses):
        return _invalid("threshold exceeds configured witness count",
                        configured_witnesses=len(witnesses), threshold=threshold)
    if not isinstance(authority_public_key, Ed25519PublicKey):
        return _invalid("authority_public_key must be Ed25519")

    ids: set[str] = set()
    key_fingerprints: set[str] = set()
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for index, witness in enumerate(witnesses):
        if not isinstance(witness, Mapping):
            rejected.append({"index": index, "reason": "witness entry is not a mapping"})
            continue
        witness_id = witness.get("witness_id")
        if not isinstance(witness_id, str) or not witness_id.strip():
            rejected.append({"index": index, "reason": "witness_id is missing"})
            continue
        if witness_id in ids:
            return _invalid(f"duplicate witness_id: {witness_id}")
        ids.add(witness_id)
        key = witness.get("receipt_public_key")
        try:
            fingerprint = _key_fingerprint(key)
        except (ValueError, TypeError) as exc:
            rejected.append({"witness_id": witness_id, "reason": str(exc)})
            continue
        if fingerprint in key_fingerprints:
            return _invalid(
                f"duplicate receipt signing key across witness entries: {witness_id}",
                duplicate_key_fingerprint=fingerprint,
            )
        key_fingerprints.add(fingerprint)
        report = assess_checkpoint_recovery(
            anchor_receipts=witness.get("anchor_receipts", []),
            receipt_public_key=key,
            expected_anchor_domain_fingerprint=expected_anchor_domain_fingerprint,
            candidate_tree_head=candidate_tree_head,
            authority_public_key=authority_public_key,
            expected_log_id=expected_log_id,
            local_pin=local_pin,
        )
        if not report.get("valid"):
            rejected.append({
                "witness_id": witness_id,
                "receipt_key_fingerprint": fingerprint,
                "errors": report.get("errors", []),
            })
            continue
        accepted.append({
            "witness_id": witness_id,
            "receipt_key_fingerprint": fingerprint,
            "checkpoint_state_sha256": report["anchored_checkpoint_state_sha256"],
            "anchor_sequence": report["anchor_sequence"],
            "local_pin_status": report["local_pin_status"],
        })

    distinct_states = {item["checkpoint_state_sha256"] for item in accepted}
    if len(distinct_states) > 1:
        return _invalid(
            "valid witnesses attest conflicting checkpoint states; fork requires investigation",
            accepted_witnesses=accepted,
            rejected_witnesses=rejected,
            conflicting_checkpoint_state_digests=sorted(distinct_states),
        )
    if len(accepted) < threshold:
        return _invalid(
            "insufficient valid independent-key witness histories for quorum",
            accepted_witnesses=accepted,
            rejected_witnesses=rejected,
            valid_witness_count=len(accepted),
            threshold=threshold,
        )

    return {
        "schema": QUORUM_SCHEMA,
        "valid": True,
        "errors": [],
        "quorum_reached": True,
        "threshold": threshold,
        "valid_witness_count": len(accepted),
        "configured_witness_count": len(witnesses),
        "accepted_witnesses": accepted,
        "rejected_witnesses": rejected,
        "checkpoint_state_sha256": next(iter(distinct_states)),
        "candidate_tree_head": dict(candidate_tree_head),
        "local_pin_statuses": sorted({item["local_pin_status"] for item in accepted}),
        "distinct_receipt_signing_keys": len(key_fingerprints),
        "operator_or_infrastructure_independence_established": False,
        "trusted_time_established": False,
        "scientific_truth_established": False,
    }


def _invalid(
    *errors: str,
    **details: Any,
) -> dict[str, Any]:
    return {
        "schema": QUORUM_SCHEMA,
        "valid": False,
        "errors": list(errors),
        "quorum_reached": False,
        "recommended_operator_action": "STOP_AND_INVESTIGATE",
        "operator_or_infrastructure_independence_established": False,
        "trusted_time_established": False,
        "scientific_truth_established": False,
        **details,
    }
