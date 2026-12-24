"""Coordinator-side fan-out and evidence-dossier assembly for verifier hosts."""
from __future__ import annotations
import hashlib
from datetime import datetime
from typing import Any, Callable
from .host_challenge import issue_host_challenge, validate_challenge_response
from .independent_verifier_receipt import canonical_receipt_bytes

class HostOrchestrationError(ValueError):
    """Invalid coordinator configuration or workload."""

_BINDINGS = ("run_id", "receipt_digest", "source_digest", "dependency_digest", "image_digest")

def _receipt_digest(receipt: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_receipt_bytes(receipt)).hexdigest()

def coordinate_verifier_hosts(*, coordinator_private_key: bytes,
    coordinator_public_key: bytes, workload: dict[str, str],
    hosts: list[dict[str, Any]], now: datetime | None = None,
    ttl_seconds: int = 180,
    dispatch: Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Issue, dispatch, validate, and aggregate one signed challenge per host.

    Host entries require unique host_id, runner_id, and trust_store. A host
    callback or shared dispatch(host, challenge) callback returns a W9.10
    response. Receipt digest agreement is checked before durable nonce use.
    """
    if not isinstance(workload, dict):
        raise HostOrchestrationError("workload must be an object")
    for field in _BINDINGS:
        if not isinstance(workload.get(field), str) or not workload[field].strip():
            raise HostOrchestrationError(f"workload missing nonempty {field}")
    if not isinstance(hosts, list) or not hosts:
        raise HostOrchestrationError("hosts must be a nonempty list")
    entries, seen = [], set()
    for index, host in enumerate(hosts):
        if not isinstance(host, dict):
            raise HostOrchestrationError(f"hosts[{index}] must be an object")
        host_id, runner_id = host.get("host_id"), host.get("runner_id")
        if not isinstance(host_id, str) or not host_id.strip():
            raise HostOrchestrationError(f"hosts[{index}].host_id must be nonempty")
        if not isinstance(runner_id, str) or not runner_id.strip():
            raise HostOrchestrationError(f"hosts[{index}].runner_id must be nonempty")
        if host_id in seen:
            raise HostOrchestrationError(f"duplicate host_id: {host_id}")
        seen.add(host_id)
        if host.get("trust_store") is None:
            raise HostOrchestrationError(f"hosts[{index}] requires a trust_store")
        callback = host.get("dispatch") or dispatch
        if not callable(callback):
            raise HostOrchestrationError(f"hosts[{index}] requires a dispatch callback")
        entries.append((host, callback))

    results = []
    for host, callback in entries:
        host_id, runner_id = host["host_id"], host["runner_id"]
        expected = {"host_id": host_id, "runner_id": runner_id, **workload}
        record = {
            "host_id": host_id, "runner_id": runner_id,
            "challenge_issued": False, "response_received": False,
            "attestation_accepted": False, "nonce_consumed_persistently": False,
            "status": "BLOCKED", "errors": [],
            "independent_host_established": False,
            "theorem_verified": False, "solution_claim": False,
        }
        try:
            challenge = issue_host_challenge(
                coordinator_private_key=coordinator_private_key,
                expected=expected, ttl_seconds=ttl_seconds, now=now)
            record["challenge_issued"] = True
            response = callback(host, challenge)
            if not isinstance(response, dict):
                raise ValueError("dispatch did not return a response object")
            record["response_received"] = True
            if response.get("status") != "HOST_RESPONSE_READY":
                raise ValueError("host response status is not HOST_RESPONSE_READY")
            attestation, receipt = response.get("attestation"), response.get("execution_receipt")
            summary = response.get("execution_summary")
            if not isinstance(attestation, dict) or not isinstance(receipt, dict):
                raise ValueError("response must include attestation and execution_receipt objects")
            if not isinstance(summary, dict):
                raise ValueError("response must include execution_summary")
            digest = _receipt_digest(receipt)
            if attestation.get("execution_receipt_digest") != digest:
                raise ValueError("execution receipt digest does not match signed host attestation")
            if summary.get("execution_receipt_digest") != digest:
                raise ValueError("execution summary receipt digest mismatch")
            if receipt.get("exit_code") != 0 or receipt.get("outcome") != "SUCCESS":
                raise ValueError("host execution receipt does not report successful execution")
            if summary.get("exit_code") != 0 or summary.get("outcome") != "SUCCESS":
                raise ValueError("execution summary does not report successful execution")
            if receipt.get("run_id") != workload["run_id"]:
                raise ValueError("execution receipt run_id does not match coordinator workload")
            validation = validate_challenge_response(
                challenge, attestation,
                coordinator_public_key=coordinator_public_key,
                trust_store=host["trust_store"], expected=expected, now=now)
            record["validation"] = validation
            record["status"] = validation.get("status", "BLOCKED")
            record["errors"] = validation.get("errors", [])
            record["nonce_consumed_persistently"] = validation.get("nonce_consumed_persistently") is True
            record["attestation_accepted"] = record["status"] == "HOST_ATTESTATION_VALID"
        except Exception as exc:
            record["errors"] = [str(exc)]
        results.append(record)

    accepted = sum(item["attestation_accepted"] for item in results)
    return {
        "schema": "imia.multi-host-verification-dossier.v1",
        "status": "ALL_HOSTS_ACCEPTED" if accepted == len(results) else ("PARTIAL" if accepted else "BLOCKED"),
        "workload": dict(workload), "host_count": len(results),
        "accepted_host_count": accepted, "rejected_host_count": len(results) - accepted,
        "hosts": results, "independent_host_count": 0,
        "independent_mathematical_reproductions": 0, "formal_proofs": 0,
        "human_mathematical_reviews": 0, "theorem_verified": False, "solution_claim": False,
        "assurance_limitations": [
            "Acceptance authenticates an enrolled key, not physical or administrative host independence.",
            "Dispatch callbacks do not establish SSH/TLS transport authentication.",
            "Successful verifier execution does not establish theorem correctness.",
            "Trust-store integrity, key governance, and host separation require external controls.",
        ],
    }
