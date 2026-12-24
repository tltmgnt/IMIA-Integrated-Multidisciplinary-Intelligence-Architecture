from __future__ import annotations

import base64
import hashlib
import json
from datetime import datetime, timezone

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.host_challenge import issue_host_challenge, validate_challenge_response
from imia.host_trust_store import SQLiteHostTrustStore
from imia.independent_verifier_receipt import canonical_receipt_bytes
from imia.verifier_host_agent import (
    VerifierHostAgent, VerifierHostAgentError, serve_stdio_once,
)
from imia.verifier_runner import hash_source_tree


def raw_private(key):
    return key.private_bytes(
        serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
        serialization.NoEncryption(),
    )


def raw_public(key):
    return key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw,
    )


@pytest.fixture
def setup(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "verify.py").write_text("print('verified')\n")
    lock = tmp_path / "requirements.lock"
    lock.write_text("cryptography==46.0.0\n")
    coordinator = Ed25519PrivateKey.generate()
    host = Ed25519PrivateKey.generate()
    receipt_key = Ed25519PrivateKey.generate()
    image = "registry.example/imia-verifier@sha256:" + "e" * 64
    now = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)
    expected = {
        "host_id": "host-b", "runner_id": "runner-b", "run_id": "run-001",
        "receipt_digest": "a" * 64,
        "source_digest": hash_source_tree(source),
        "dependency_digest": hashlib.sha256(lock.read_bytes()).hexdigest(),
        "image_digest": "e" * 64,
    }
    challenge = issue_host_challenge(
        coordinator_private_key=raw_private(coordinator),
        expected=expected, ttl_seconds=180, now=now,
    )
    spec = {
        "source_dir": source, "command": ["python", "verify.py"],
        "image": image, "run_id": "run-001", "theorem_digest": "f" * 64,
        "verifier_id": "independent-verifier-b", "verifier_key_id": "receipt-key-b",
        "implementation_id": "impl-b", "environment_id": "env-b",
        "toolchain": "python-3.12", "dependency_lock": lock,
        "method": "method-b", "method_difference": "method-a",
        "private_key_raw": raw_private(receipt_key),
        "receipt_public_key": raw_public(receipt_key),
        "primary_producer": {
            "operator_id": "primary-operator",
            "implementation_id": "impl-a",
            "environment_id": "env-a",
        },
    }

    def fake_runner(**kwargs):
        assert kwargs["run_id"] == "run-001"
        receipt = {
            "schema": "imia.independent-verifier-receipt.v1",
            "receipt_id": "receipt-b", "run_id": "run-001",
            "candidate_digest": expected["source_digest"],
            "theorem_digest": "f" * 64, "output_digest": "1" * 64,
            "verifier_id": "independent-verifier-b",
            "verifier_key_id": "receipt-key-b",
            "implementation_id": "impl-b", "environment_id": "env-b",
            "toolchain": "python-3.12",
            "dependency_digest": expected["dependency_digest"],
            "command": ["python", "verify.py"], "method": "method-b",
            "method_difference": "method-a", "started_at": now.isoformat(),
            "completed_at": now.isoformat(), "exit_code": 0,
            "outcome": "SUCCESS", "runner": {"image": image},
        }
        receipt["signature"] = base64.b64encode(
            receipt_key.sign(canonical_receipt_bytes(receipt))
        ).decode("ascii")
        return {
            "runner_execution_observed": True,
            "receipt": receipt,
            "stdout": "verified\n", "stderr": "",
        }

    agent = VerifierHostAgent(
        host_id="host-b", host_key_id="host-key-b",
        host_private_key=raw_private(host),
        coordinator_public_key=raw_public(coordinator),
        runner_id="runner-b", run_spec=spec, runner=fake_runner,
    )
    return {
        "agent": agent, "challenge": challenge, "expected": expected,
        "coordinator": coordinator, "host": host, "now": now,
    }


def test_agent_generates_signed_response_and_durable_acceptance(tmp_path, setup):
    result = setup["agent"].handle_challenge(setup["challenge"], now=setup["now"])
    assert result["status"] == "HOST_RESPONSE_READY"
    assert result["theorem_verified"] is False
    store = SQLiteHostTrustStore(tmp_path / "trust.db")
    store.enroll_host_key(
        key_id="host-key-b", host_id="host-b",
        public_key=raw_public(setup["host"]), actor="test",
    )
    accepted = validate_challenge_response(
        setup["challenge"], result["attestation"],
        coordinator_public_key=raw_public(setup["coordinator"]),
        trust_store=store, expected=setup["expected"], now=setup["now"],
    )
    assert accepted["status"] == "HOST_ATTESTATION_VALID"
    assert accepted["nonce_consumed_persistently"] is True


def test_agent_rejects_wrong_source_before_runner(setup):
    (setup["agent"].run_spec["source_dir"] / "tampered.py").write_text("changed\n")
    with pytest.raises(VerifierHostAgentError, match="source_digest"):
        setup["agent"].handle_challenge(setup["challenge"], now=setup["now"])


def test_agent_rejects_wrong_coordinator_signature(setup):
    other = Ed25519PrivateKey.generate()
    agent = VerifierHostAgent(
        host_id="host-b", host_key_id="host-key-b",
        host_private_key=raw_private(setup["host"]),
        coordinator_public_key=raw_public(other), runner_id="runner-b",
        run_spec=setup["agent"].run_spec, runner=setup["agent"]._runner,
    )
    with pytest.raises(VerifierHostAgentError, match="challenge rejected"):
        agent.handle_challenge(setup["challenge"], now=setup["now"])


def test_agent_refuses_failed_execution(setup):
    def failed(**kwargs):
        return {
            "runner_execution_observed": True,
            "receipt": {"run_id": "run-001", "exit_code": 2, "outcome": "FAILED"},
        }
    agent = VerifierHostAgent(
        host_id="host-b", host_key_id="host-key-b",
        host_private_key=raw_private(setup["host"]),
        coordinator_public_key=raw_public(setup["coordinator"]),
        runner_id="runner-b", run_spec=setup["agent"].run_spec, runner=failed,
    )
    with pytest.raises(VerifierHostAgentError, match="did not succeed"):
        agent.handle_challenge(setup["challenge"], now=setup["now"])


def test_agent_rejects_forged_runner_receipt(setup):
    def forged(**kwargs):
        result = setup["agent"]._runner(**kwargs)
        result["receipt"]["output_digest"] = "2" * 64
        return result
    agent = VerifierHostAgent(
        host_id="host-b", host_key_id="host-key-b",
        host_private_key=raw_private(setup["host"]),
        coordinator_public_key=raw_public(setup["coordinator"]),
        runner_id="runner-b", run_spec=setup["agent"].run_spec, runner=forged,
    )
    with pytest.raises(VerifierHostAgentError, match="receipt signature"):
        agent.handle_challenge(setup["challenge"], now=setup["now"])


def test_stdio_transport_accepts_one_challenge(setup):
    from io import StringIO

    # The stdio adapter uses the host's real clock. Issue a fresh challenge
    # rather than reusing the fixture's fixed timestamp, which may be expired
    # by the time CI reaches this test.
    now = datetime.now(timezone.utc)
    challenge = issue_host_challenge(
        coordinator_private_key=raw_private(setup["coordinator"]),
        expected=setup["expected"],
        ttl_seconds=180,
        now=now,
    )
    stdin = StringIO(json.dumps({"challenge": challenge}) + "\n")
    stdout = StringIO()
    status = serve_stdio_once(setup["agent"], stdin=stdin, stdout=stdout)
    response = json.loads(stdout.getvalue())
    assert status == 0, response
    assert response["status"] == "HOST_RESPONSE_READY"


def test_stdio_transport_rejects_extra_request_fields(setup):
    from io import StringIO
    stdin = StringIO(json.dumps({
        "challenge": setup["challenge"], "command": ["rm", "-rf", "/"],
    }) + "\n")
    stdout = StringIO()
    status = serve_stdio_once(setup["agent"], stdin=stdin, stdout=stdout)
    assert status == 1
    assert json.loads(stdout.getvalue())["status"] == "BLOCKED"
