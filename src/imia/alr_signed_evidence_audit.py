"""Durably audit ALR detached-signature verification through ResearchEventStore.

This adapter does not create a key registry or infer signer identity. The caller
must resolve the trusted public key through an independently governed trust
source and pass its stable key identifier alongside the public key.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
from collections.abc import Mapping, Sequence
from typing import Any

from imia.research_event_store import (
    ZERO_DIGEST,
    ResearchEventIntegrityError,
    ResearchEventStore,
    event_digest,
)

AUTHENTICATION = "ED25519_SIGNATURE_VERIFIED"
ACCEPTED_EVENT = "ALR_SIGNED_EVIDENCE_VERIFICATION_ACCEPTED"
REJECTED_EVENT = "ALR_SIGNED_EVIDENCE_VERIFICATION_REJECTED"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _hex_bytes(value: str, expected_bytes: int) -> bytes | None:
    if not isinstance(value, str) or len(value) != expected_bytes * 2:
        return None
    try:
        raw = value.encode("ascii")
        if any(byte not in b"0123456789abcdefABCDEF" for byte in raw):
            return None
        return bytes.fromhex(value)
    except (UnicodeEncodeError, ValueError):
        return None


def _append_audit_event(
    store: ResearchEventStore,
    session_id: str,
    *,
    event_type: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Append one event to the existing verified hash chain, then re-verify it."""
    current = store.verify(session_id)
    if current.get("valid") is not True:
        raise ResearchEventIntegrityError("existing research event chain is not valid")
    events = store.read_events(session_id)
    sequence = len(events)
    previous = events[-1]["event_digest"] if events else ZERO_DIGEST
    event: dict[str, Any] = {
        "sequence": sequence,
        "event_type": event_type,
        "payload": payload,
        "previous_digest": previous,
    }
    event["event_digest"] = event_digest(event)
    store.append_event(session_id, event)
    verified = store.verify(session_id)
    if verified.get("valid") is not True or verified.get("event_count") != sequence + 1:
        raise ResearchEventIntegrityError("audit append did not survive chain verification")
    return {
        "sequence": sequence,
        "event_digest": event["event_digest"],
        "session_head_digest": verified["head_digest"],
    }


def verify_and_record_alr_signed_evidence(
    *,
    bundle_path: str | Path,
    trusted_public_key_hex: str,
    signature_hex: str,
    verifier_command: Sequence[str],
    event_store: ResearchEventStore,
    session_id: str,
    trusted_key_id: str,
    verifier_commit: str,
    timeout_seconds: float = 30.0,
    trust_policy_binding: Mapping[str, Any] | None = None,
    policy_authorization_error: str | None = None,
) -> dict[str, Any]:
    """Invoke the Rust verifier and durably record accepted or rejected attempts.

    A successful return requires both a valid Rust verdict and a verified durable
    ResearchEventStore append. If persistence fails, this function raises rather
    than returning an authenticated success without its required audit record.
    """
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id is required")
    if not isinstance(trusted_key_id, str) or not trusted_key_id.strip():
        raise ValueError("trusted_key_id is required")
    if not isinstance(verifier_commit, str) or re.fullmatch(r"[0-9a-f]{40}", verifier_commit) is None:
        raise ValueError("verifier_commit must be a full lowercase 40-character Git SHA")
    if (
        not isinstance(verifier_command, Sequence)
        or isinstance(verifier_command, (str, bytes))
        or not verifier_command
    ):
        raise ValueError("verifier_command must be a non-empty argument sequence")
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, (int, float))
        or timeout_seconds <= 0
    ):
        raise ValueError("timeout_seconds must be positive")

    path = Path(bundle_path)
    bundle_bytes: bytes | None
    input_error: str | None = None
    try:
        bundle_bytes = path.read_bytes()
    except OSError as exc:
        bundle_bytes = None
        input_error = f"bundle_read_error:{type(exc).__name__}"

    public_key = _hex_bytes(trusted_public_key_hex, 32)
    signature = _hex_bytes(signature_hex, 64)
    key_fingerprint = _sha256(public_key) if public_key is not None else None
    signature_digest = _sha256(signature) if signature is not None else None

    started = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    completed: subprocess.CompletedProcess[str] | None = None
    failure_class: str | None = input_error
    failure_detail: str | None = input_error
    verdict: dict[str, Any] | None = None
    partial_stdout = b""
    partial_stderr = b""

    if policy_authorization_error is not None:
        failure_class = "TRUST_POLICY_DENIED"
        failure_detail = str(policy_authorization_error)[:1000]
    if input_error is None and policy_authorization_error is None:
        command = [str(item) for item in verifier_command]
        command.extend([str(path), trusted_public_key_hex, signature_hex])
        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=float(timeout_seconds),
                check=False,
            )
            try:
                parsed = json.loads(completed.stdout)
                if isinstance(parsed, dict):
                    verdict = parsed
                else:
                    failure_class = "VERIFIER_PROTOCOL_ERROR"
                    failure_detail = "verifier output must be a JSON object"
            except (TypeError, ValueError):
                failure_class = "VERIFIER_PROTOCOL_ERROR"
                failure_detail = "verifier output is not valid JSON"
            if completed.returncode != 0:
                failure_class = "VERIFIER_REJECTED"
                failure_detail = (
                    verdict.get("error", "verifier returned a non-zero exit status")
                    if verdict else "verifier returned a non-zero exit status"
                )
            elif not (
                verdict
                and verdict.get("valid") is True
                and verdict.get("authentication") == AUTHENTICATION
                and isinstance(verdict.get("evidence_verdict"), dict)
                and verdict["evidence_verdict"].get("valid") is True
            ):
                failure_class = "VERIFIER_PROTOCOL_ERROR"
                failure_detail = "verifier did not return the required authenticated evidence verdict"
        except subprocess.TimeoutExpired as exc:
            failure_class = "VERIFIER_TIMEOUT"
            failure_detail = "signature verifier exceeded its execution timeout"
            partial_stdout = (
                exc.stdout.encode("utf-8") if isinstance(exc.stdout, str)
                else exc.stdout or b""
            )
            partial_stderr = (
                exc.stderr.encode("utf-8") if isinstance(exc.stderr, str)
                else exc.stderr or b""
            )
        except OSError as exc:
            failure_class = "VERIFIER_UNAVAILABLE"
            failure_detail = f"verifier launch failed: {type(exc).__name__}"

    accepted = failure_class is None
    stdout_bytes = completed.stdout.encode("utf-8") if completed else partial_stdout
    stderr_bytes = completed.stderr.encode("utf-8") if completed else partial_stderr
    payload = {
        "schema": "imia.alr-signed-verification-event/1.0",
        "outcome": "AUTHENTICATED_AND_BUNDLE_VALIDATED" if accepted else "REJECTED",
        "session_id": session_id,
        "trusted_key_id": trusted_key_id,
        "trusted_key_fingerprint_sha256": key_fingerprint,
        "bundle_path": str(path),
        "bundle_bytes_sha256": _sha256(bundle_bytes) if bundle_bytes is not None else None,
        "signature_sha256": signature_digest,
        "trust_policy_binding": dict(trust_policy_binding) if trust_policy_binding is not None else None,
        "verifier_commit": verifier_commit,
        "verifier_exit_code": completed.returncode if completed else None,
        "failure_class": failure_class,
        "failure_detail": failure_detail[:1000] if failure_detail else None,
        "verifier_stdout_sha256": _sha256(stdout_bytes),
        "verifier_stderr_sha256": _sha256(stderr_bytes),
        "content_digest": verdict.get("content_digest") if verdict else None,
        "verification_started_at_utc": started,
        "scientific_truth_established": False,
        "real_world_signer_identity_established": False,
        "physical_reproducibility_established": False,
    }
    audit = _append_audit_event(
        event_store,
        session_id,
        event_type=ACCEPTED_EVENT if accepted else REJECTED_EVENT,
        payload=payload,
    )
    report = {
        "accepted": accepted,
        "authentication": AUTHENTICATION if accepted else "REJECTED",
        "failure_class": failure_class,
        "failure_detail": failure_detail,
        "verifier_verdict": verdict,
        "audit_event": audit,
        "scientific_truth_established": False,
        "real_world_signer_identity_established": False,
        "physical_reproducibility_established": False,
    }
    if accepted:
        return report
    return report


def verify_and_record_alr_evidence_with_trust_policy(
    *,
    bundle_path: str | Path,
    signature_hex: str,
    trust_policy: Mapping[str, Any],
    authority_public_key: Any,
    key_id: str,
    required_scope: str,
    verification_time: str,
    minimum_policy_generation: int,
    expected_policy_predecessor_digest: str,
    verifier_command: Sequence[str],
    event_store: ResearchEventStore,
    session_id: str,
    verifier_commit: str,
    timeout_seconds: float = 30.0,
) -> dict[str, Any]:
    """Authorize an ALR signer under a verified policy, then durably audit the result.

    Policy-denied attempts are recorded as rejections without invoking the Rust
    verifier. Accepted policy decisions pass the policy-resolved public key to
    the Rust verifier. Every event binds the policy ID, generation, digest,
    scope, key ID/fingerprint, and caller-supplied evaluation time.
    """
    import base64
    from imia.alr_trusted_key_policy import authorize_alr_signer

    authorization = authorize_alr_signer(
        policy=trust_policy,
        authority_public_key=authority_public_key,
        key_id=key_id,
        required_scope=required_scope,
        verification_time=verification_time,
        minimum_generation=minimum_policy_generation,
        expected_previous_digest=expected_policy_predecessor_digest,
    )
    binding = {
        "policy_id": trust_policy.get("policy_id") if isinstance(trust_policy, Mapping) else None,
        "policy_generation": trust_policy.get("generation") if isinstance(trust_policy, Mapping) else None,
        "minimum_policy_generation": minimum_policy_generation,
        "expected_policy_predecessor_digest": expected_policy_predecessor_digest,
        "policy_digest_sha256": trust_policy.get("policy_digest_sha256") if isinstance(trust_policy, Mapping) else None,
        "key_id": key_id,
        "required_scope": required_scope,
        "verification_time": verification_time,
        "authorized": authorization.get("authorized") is True,
        "key_fingerprint_sha256": authorization.get("key_fingerprint_sha256"),
    }
    if authorization.get("authorized") is not True:
        detail = "; ".join(authorization.get("errors") or ["signer authorization denied"])
        return verify_and_record_alr_signed_evidence(
            bundle_path=bundle_path,
            trusted_public_key_hex="",
            signature_hex=signature_hex,
            verifier_command=verifier_command,
            event_store=event_store,
            session_id=session_id,
            trusted_key_id=key_id,
            verifier_commit=verifier_commit,
            timeout_seconds=timeout_seconds,
            trust_policy_binding=binding,
            policy_authorization_error=detail,
        )
    try:
        raw_key = base64.b64decode(authorization["public_key_base64"], validate=True)
    except (KeyError, TypeError, ValueError) as exc:
        detail = f"authorized policy key encoding invalid: {type(exc).__name__}"
        binding["authorized"] = False
        return verify_and_record_alr_signed_evidence(
            bundle_path=bundle_path,
            trusted_public_key_hex="",
            signature_hex=signature_hex,
            verifier_command=verifier_command,
            event_store=event_store,
            session_id=session_id,
            trusted_key_id=key_id,
            verifier_commit=verifier_commit,
            timeout_seconds=timeout_seconds,
            trust_policy_binding=binding,
            policy_authorization_error=detail,
        )
    return verify_and_record_alr_signed_evidence(
        bundle_path=bundle_path,
        trusted_public_key_hex=raw_key.hex(),
        signature_hex=signature_hex,
        verifier_command=verifier_command,
        event_store=event_store,
        session_id=session_id,
        trusted_key_id=key_id,
        verifier_commit=verifier_commit,
        timeout_seconds=timeout_seconds,
        trust_policy_binding=binding,
    )
