"""Challenge-driven verifier-host agent with a one-message stdio transport.

The stdio adapter is suitable for a separately provisioned SSH command channel.
It is not an SSH server, TLS endpoint, host-provisioning system, or hardware
attestation mechanism. Transport authentication and host administration remain
deployment responsibilities.
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, TextIO

from .host_attestation import canonical_attestation_bytes
from .host_challenge import verify_host_challenge
from .independent_verifier_receipt import canonical_receipt_bytes
from .verifier_runner import hash_source_tree, run_docker_verifier


class VerifierHostAgentError(RuntimeError):
    """Raised when a challenge cannot be safely executed or attested."""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _image_digest(image: str) -> str:
    marker = "@sha256:"
    if not isinstance(image, str) or marker not in image:
        raise VerifierHostAgentError("verifier image must be pinned by sha256 digest")
    digest = image.rsplit(marker, 1)[1]
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise VerifierHostAgentError("verifier image digest is malformed")
    return digest


class VerifierHostAgent:
    """Execute one preconfigured verifier workload for a signed coordinator challenge.

    The command, source directory, dependency lock, immutable image, verifier
    identity, and runner receipt key are provisioned locally. A challenge cannot
    supply or override an executable command.
    """

    def __init__(
        self,
        *,
        host_id: str,
        host_key_id: str,
        host_private_key: bytes,
        coordinator_public_key: bytes,
        runner_id: str,
        run_spec: dict[str, Any],
        runner: Callable[..., dict[str, Any]] | None = None,
    ) -> None:
        for name, value in (
            ("host_id", host_id), ("host_key_id", host_key_id),
            ("runner_id", runner_id),
        ):
            if not isinstance(value, str) or not value.strip():
                raise VerifierHostAgentError(f"{name} must be a nonempty string")
        if not isinstance(host_private_key, bytes) or len(host_private_key) != 32:
            raise VerifierHostAgentError("host_private_key must be 32 raw Ed25519 bytes")
        if not isinstance(coordinator_public_key, bytes) or len(coordinator_public_key) != 32:
            raise VerifierHostAgentError("coordinator_public_key must be 32 raw Ed25519 bytes")
        if not isinstance(run_spec, dict):
            raise VerifierHostAgentError("run_spec must be an object")
        if not isinstance(run_spec.get("receipt_public_key"), bytes) or len(run_spec["receipt_public_key"]) != 32:
            raise VerifierHostAgentError("receipt_public_key must be 32 raw Ed25519 bytes")
        if not isinstance(run_spec.get("primary_producer"), dict):
            raise VerifierHostAgentError("primary_producer must identify the primary operator, implementation, and environment")
        required = (
            "source_dir", "command", "image", "theorem_digest", "verifier_id",
            "verifier_key_id", "implementation_id", "environment_id", "toolchain",
            "dependency_lock", "method", "method_difference", "private_key_raw",
        )
        missing = [field for field in required if field not in run_spec]
        if missing:
            raise VerifierHostAgentError(f"run_spec missing fields: {', '.join(missing)}")
        if not isinstance(run_spec["command"], (list, tuple)) or not run_spec["command"]:
            raise VerifierHostAgentError("run_spec command must be a nonempty argument vector")
        _image_digest(run_spec["image"])
        self.host_id = host_id
        self.host_key_id = host_key_id
        self.host_private_key = host_private_key
        self.coordinator_public_key = coordinator_public_key
        self.runner_id = runner_id
        self.run_spec = dict(run_spec)
        self._runner = runner or run_docker_verifier

    def handle_challenge(
        self, challenge: Any, *, now: datetime | None = None,
    ) -> dict[str, Any]:
        """Verify a challenge, run the locally pinned verifier, and sign response."""
        reference = now or datetime.now(timezone.utc)
        if reference.tzinfo is None:
            raise VerifierHostAgentError("now must be timezone-aware")
        expected = {
            "host_id": self.host_id,
            "runner_id": self.runner_id,
            "run_id": challenge.get("run_id") if isinstance(challenge, dict) else "",
            "receipt_digest": challenge.get("receipt_digest") if isinstance(challenge, dict) else "",
            "source_digest": challenge.get("source_digest") if isinstance(challenge, dict) else "",
            "dependency_digest": challenge.get("dependency_digest") if isinstance(challenge, dict) else "",
            "image_digest": challenge.get("image_digest") if isinstance(challenge, dict) else "",
        }
        verified = verify_host_challenge(
            challenge, coordinator_public_key=self.coordinator_public_key,
            expected=expected, now=reference,
        )
        if verified.get("status") != "CHALLENGE_VALID":
            raise VerifierHostAgentError(
                "coordinator challenge rejected: " + "; ".join(verified.get("errors", []))
            )

        source_digest = hash_source_tree(self.run_spec["source_dir"])
        lock_path = Path(self.run_spec["dependency_lock"]).resolve(strict=True)
        if not lock_path.is_file():
            raise VerifierHostAgentError("dependency_lock must be a regular file")
        dependency_digest = _sha256(lock_path.read_bytes())
        image_digest = _image_digest(self.run_spec["image"])
        actual = {
            "host_id": self.host_id,
            "runner_id": self.runner_id,
            "run_id": self.run_spec.get("run_id", expected["run_id"]),
            "receipt_digest": expected["receipt_digest"],
            "source_digest": source_digest,
            "dependency_digest": dependency_digest,
            "image_digest": image_digest,
        }
        for field, value in actual.items():
            if value != expected.get(field):
                raise VerifierHostAgentError(
                    f"locally provisioned workload does not match challenge: {field}"
                )
        if self.run_spec.get("run_id", expected["run_id"]) != expected["run_id"]:
            raise VerifierHostAgentError("local run_id does not match challenge")

        execution_spec = dict(self.run_spec)
        execution_spec["run_id"] = expected["run_id"]
        execution = self._runner(**execution_spec)
        if not isinstance(execution, dict) or execution.get("runner_execution_observed") is not True:
            raise VerifierHostAgentError("runner did not provide an execution-observed result")
        receipt = execution.get("receipt")
        if not isinstance(receipt, dict):
            raise VerifierHostAgentError("runner did not return a signed verifier receipt")
        if receipt.get("exit_code") != 0 or receipt.get("outcome") != "SUCCESS":
            raise VerifierHostAgentError("verifier execution did not succeed; no success attestation issued")
        if receipt.get("run_id") != expected["run_id"]:
            raise VerifierHostAgentError("runner receipt run_id does not match challenge")
        if receipt.get("candidate_digest") != source_digest:
            raise VerifierHostAgentError("runner receipt source digest does not match local source")
        if receipt.get("dependency_digest") != dependency_digest:
            raise VerifierHostAgentError("runner receipt dependency digest does not match lock file")
        runner_meta = receipt.get("runner")
        if not isinstance(runner_meta, dict) or runner_meta.get("image") != self.run_spec["image"]:
            raise VerifierHostAgentError("runner receipt image does not match configured immutable image")
        from .independent_verifier_receipt import validate_signed_verifier_receipt
        receipt_validation = validate_signed_verifier_receipt(
            receipt,
            trusted_public_keys={self.run_spec["verifier_key_id"]: self.run_spec["receipt_public_key"]},
            expected={
                "run_id": expected["run_id"],
                "candidate_digest": source_digest,
                "theorem_digest": self.run_spec["theorem_digest"],
                "output_digest": receipt.get("output_digest"),
            },
            producer=self.run_spec["primary_producer"],
        )
        if receipt_validation.get("status") != "SIGNED_RECEIPT_VALID":
            raise VerifierHostAgentError(
                "runner receipt signature or independence bindings rejected: "
                + "; ".join(receipt_validation.get("errors", []))
            )

        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        challenge_digest = verified["challenge_digest"]
        issued_at = reference.astimezone(timezone.utc)
        expires_at = datetime.fromisoformat(
            challenge["expires_at"].replace("Z", "+00:00")
        ).astimezone(timezone.utc)
        unsigned = {
            "schema": "imia.verifier-host-attestation.v1",
            "attestation_id": str(uuid.uuid4()),
            "host_id": self.host_id,
            "host_key_id": self.host_key_id,
            "runner_id": self.runner_id,
            "run_id": expected["run_id"],
            "receipt_digest": expected["receipt_digest"],
            "source_digest": source_digest,
            "dependency_digest": dependency_digest,
            "image_digest": image_digest,
            "nonce": verified["nonce"],
            "issued_at": issued_at.isoformat(),
            "expires_at": expires_at.isoformat(),
            "challenge_id": verified["challenge_id"],
            "challenge_digest": challenge_digest,
            "execution_receipt_digest": _sha256(canonical_receipt_bytes(receipt)),
            "execution_outcome": "SUCCESS",
        }
        signature = Ed25519PrivateKey.from_private_bytes(
            self.host_private_key
        ).sign(canonical_attestation_bytes(unsigned))
        attestation = {
            **unsigned,
            "signature": base64.b64encode(signature).decode("ascii"),
        }
        return {
            "schema": "imia.verifier-host-response.v1",
            "status": "HOST_RESPONSE_READY",
            "challenge_id": verified["challenge_id"],
            "attestation": attestation,
            "execution_receipt": receipt,
            "execution_summary": {
                "exit_code": receipt["exit_code"],
                "outcome": receipt["outcome"],
                "execution_receipt_digest": unsigned["execution_receipt_digest"],
            },
            "remote_transport_observed": False,
            "independent_host_established": False,
            "theorem_verified": False,
            "solution_claim": False,
        }


def serve_stdio_once(
    agent: VerifierHostAgent,
    *,
    stdin: TextIO = sys.stdin,
    stdout: TextIO = sys.stdout,
    max_request_bytes: int = 1_048_576,
) -> int:
    """Process exactly one JSON challenge from stdin and emit one JSON response.

    A supervisor can invoke this module over a separately authenticated SSH
    command channel. This function itself does not establish transport security.
    """
    raw = stdin.readline(max_request_bytes + 1)
    if not raw:
        return 2
    if len(raw.encode("utf-8")) > max_request_bytes or not raw.endswith("\n"):
        response = {"status": "BLOCKED", "errors": ["request is oversized or not newline-terminated"]}
        stdout.write(json.dumps(response, sort_keys=True) + "\n")
        stdout.flush()
        return 2
    try:
        request = json.loads(raw)
        if not isinstance(request, dict) or set(request) != {"challenge"}:
            raise ValueError("request must contain exactly one challenge field")
        response = agent.handle_challenge(request["challenge"])
        stdout.write(json.dumps(response, sort_keys=True, separators=(",", ":")) + "\n")
        stdout.flush()
        return 0
    except Exception as exc:
        stdout.write(json.dumps({
            "status": "BLOCKED",
            "errors": [str(exc)],
            "theorem_verified": False,
            "solution_claim": False,
        }, sort_keys=True) + "\n")
        stdout.flush()
        return 1
