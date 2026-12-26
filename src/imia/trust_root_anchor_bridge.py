"""Bridge durable trust-root snapshots to the W27.5/W27.6 remote anchor.

The W27 anchor sequence is deliberately independent of trust-root event_count:
one accepted checkpoint receipt advances the anchor sequence by one, while
the snapshot's event_count may advance by any non-negative amount.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from typing import Any

from imia.w27_5_trust_anchor import (
    TrustAnchorError,
    _canonical,
    create_anchor_update_request,
    verify_anchor_receipt,
)

_HEX = re.compile(r"^[0-9a-f]{64}$")
SNAPSHOT_SCHEMA = "imia.durable-trust-root-snapshot.v1"
DOMAIN_SCHEMA = "imia.trust-root-anchor-domain.v1"


class TrustRootAnchorBridgeError(RuntimeError):
    """A trust-root checkpoint cannot be safely prepared or acknowledged."""


def _snapshot_identity(snapshot: Mapping[str, Any]) -> tuple[str, int, str, str, str]:
    if not isinstance(snapshot, Mapping) or snapshot.get("schema") != SNAPSHOT_SCHEMA:
        raise TrustRootAnchorBridgeError("unsupported trust-root snapshot schema")
    store_id = snapshot.get("store_id")
    event_count = snapshot.get("event_count")
    head_digest = snapshot.get("head_digest")
    if not isinstance(store_id, str) or not store_id.strip():
        raise TrustRootAnchorBridgeError("snapshot store_id is required")
    if isinstance(event_count, bool) or not isinstance(event_count, int) or event_count < 0:
        raise TrustRootAnchorBridgeError("snapshot event_count must be non-negative")
    if not isinstance(head_digest, str) or not _HEX.fullmatch(head_digest):
        raise TrustRootAnchorBridgeError("snapshot head_digest must be lowercase SHA-256")
    try:
        snapshot_bytes = _canonical(dict(snapshot))
    except TrustAnchorError as exc:
        raise TrustRootAnchorBridgeError("snapshot is not canonical JSON") from exc
    snapshot_digest = hashlib.sha256(snapshot_bytes).hexdigest()
    domain = hashlib.sha256(_canonical({
        "schema": DOMAIN_SCHEMA,
        "store_id": store_id,
    })).hexdigest()
    return store_id, event_count, head_digest, snapshot_digest, domain


def prepare_trust_root_anchor_update(
    *,
    snapshot: Mapping[str, Any],
    request_id: str,
    expected_anchor_sequence: int,
    expected_snapshot_sha256: str | None,
    authorization_private_key: Any,
) -> dict[str, Any]:
    """Prepare one W27.5 signed CAS update for a durable trust-root snapshot.

    Anchor sequence counts accepted checkpoint receipts, not trust-root events.
    The full canonical snapshot digest is anchored, binding store ID, event
    count, and event-chain head in one value.
    """
    if isinstance(expected_anchor_sequence, bool) or not isinstance(
        expected_anchor_sequence, int
    ) or expected_anchor_sequence < 0:
        raise TrustRootAnchorBridgeError("expected_anchor_sequence must be non-negative")
    if (expected_anchor_sequence == 0) != (expected_snapshot_sha256 is None):
        raise TrustRootAnchorBridgeError("anchor sequence/digest pair is inconsistent")
    if expected_snapshot_sha256 is not None and (
        not isinstance(expected_snapshot_sha256, str)
        or not _HEX.fullmatch(expected_snapshot_sha256)
    ):
        raise TrustRootAnchorBridgeError("expected snapshot digest must be lowercase SHA-256")

    store_id, event_count, head_digest, snapshot_digest, domain = _snapshot_identity(snapshot)
    try:
        request = create_anchor_update_request(
            request_id=request_id,
            root_fingerprint=domain,
            expected_sequence=expected_anchor_sequence,
            expected_snapshot_sha256=expected_snapshot_sha256,
            next_sequence=expected_anchor_sequence + 1,
            next_snapshot_sha256=snapshot_digest,
            authorization_private_key=authorization_private_key,
        )
    except (TrustAnchorError, TypeError, ValueError) as exc:
        raise TrustRootAnchorBridgeError(f"cannot prepare remote anchor request: {exc}") from exc
    return {
        "request": request,
        "store_id": store_id,
        "anchor_domain_fingerprint": domain,
        "snapshot_sha256": snapshot_digest,
        "snapshot_event_count": event_count,
        "snapshot_head_digest": head_digest,
        "expected_anchor_sequence": expected_anchor_sequence,
        "expected_snapshot_sha256": expected_snapshot_sha256,
        "next_anchor_sequence": expected_anchor_sequence + 1,
    }


def verify_trust_root_anchor_receipt(
    *,
    receipt: Mapping[str, Any],
    receipt_public_key: Any,
    prepared_update: Mapping[str, Any],
) -> dict[str, Any]:
    """Verify service signature and bind every receipt field to the prepared CAS."""
    errors: list[str] = []
    request = prepared_update.get("request") if isinstance(prepared_update, Mapping) else None
    if not isinstance(request, Mapping):
        return {"valid": False, "errors": ["prepared update request is missing"]}
    try:
        checked = verify_anchor_receipt(
            receipt=receipt, receipt_public_key=receipt_public_key,
        )
        if not checked.get("valid"):
            errors.extend(checked.get("errors", []))
        expected = {
            "request_id": request["request_id"],
            "request_payload_sha256": hashlib.sha256(_canonical(dict(request))).hexdigest(),
            "root_fingerprint": prepared_update["anchor_domain_fingerprint"],
            "expected_sequence": prepared_update["expected_anchor_sequence"],
            "expected_snapshot_sha256": prepared_update["expected_snapshot_sha256"],
            "next_sequence": prepared_update["next_anchor_sequence"],
            "next_snapshot_sha256": prepared_update["snapshot_sha256"],
        }
        for field, value in expected.items():
            if receipt.get(field) != value:
                errors.append(f"receipt {field} does not match prepared trust-root update")
    except (TrustAnchorError, KeyError, TypeError, ValueError) as exc:
        errors.append(f"receipt or prepared update is malformed: {exc}")
    return {
        "valid": not errors,
        "errors": errors,
        "store_id": prepared_update.get("store_id"),
        "snapshot_sha256": prepared_update.get("snapshot_sha256"),
        "snapshot_event_count": prepared_update.get("snapshot_event_count"),
        "snapshot_head_digest": prepared_update.get("snapshot_head_digest"),
        "anchor_sequence": prepared_update.get("next_anchor_sequence"),
        "signature_verification_passed": not errors,
        "anchor_administration_independence_established": False,
        "trusted_time_established": False,
        "source_history_completeness_established": False,
    }


def submit_trust_root_anchor_update(
    *,
    client: Any,
    prepared_update: Mapping[str, Any],
) -> dict[str, Any]:
    """Submit the exact prepared request through a W27.6-compatible client.

    On ambiguous transport failure, callers must retry this exact request with
    the same request_id; they must not create a fresh request ID.
    """
    if not callable(getattr(client, "compare_and_swap", None)):
        raise TypeError("client must provide compare_and_swap(request=...)")
    request = prepared_update.get("request") if isinstance(prepared_update, Mapping) else None
    if not isinstance(request, Mapping):
        raise TrustRootAnchorBridgeError("prepared update request is missing")
    try:
        receipt = client.compare_and_swap(request=request)
    except Exception as exc:
        raise TrustRootAnchorBridgeError(
            "remote anchor submission failed; reconcile the signed remote head and "
            "retry only with the same request_id if the outcome is ambiguous"
        ) from exc
    return {"receipt": receipt, "prepared_update": dict(prepared_update)}
