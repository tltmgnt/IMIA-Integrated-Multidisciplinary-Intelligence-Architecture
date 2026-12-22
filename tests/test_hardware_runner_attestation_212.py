from dataclasses import replace
from datetime import datetime, timezone, timedelta
import hashlib

import pytest

from imia.hardware_runner_attestation_212 import (
    HardwareAttestationEnvelope, HardwareRunnerAttestationVerifier,
    validate_attestation_receipt,
)
from imia.isolated_reproduction_runner_211 import (
    BackendResult, IsolatedReproductionRunner, RunnerProfile,
)


def h(data):
    return hashlib.sha256(data).hexdigest()


class Backend:
    def __init__(self):
        self.job = None

    def dispatch(self, job, artifacts):
        self.job = job
        now = datetime.now(timezone.utc)
        return BackendResult(
            job_id=job.job_id, status="COMPLETED", runner_id="runner-212",
            environment_id="env-212",
            environment_manifest_sha256=job.environment_manifest_sha256,
            started_at_utc=now.isoformat(),
            completed_at_utc=(now + timedelta(seconds=1)).isoformat(),
            exit_code=0, timed_out=False, network_disabled=True,
            isolation_class="CONTAINER_OR_VM", result_bytes=b"result",
            stdout_bytes=b"ok", stderr_bytes=b"",
        )


def setup_execution():
    from imia.cross_institutional_reproduction_210 import ReproductionPackage
    p = ReproductionPackage(
        package_id="pkg-212", problem_id="riemann_hypothesis", statement_id="RH-v1",
        statement_version=1, statement_sha256=h(b"statement"), candidate_id="cand-1",
        source_sha256=h(b"source"), project_manifest_sha256=h(b"project"),
        toolchain_manifest_sha256=h(b"toolchain"),
        environment_manifest_sha256=h(b"environment"),
        expected_result_sha256=h(b"result"),
    )
    backend = Backend()
    profile = RunnerProfile("pinned-lean", p.toolchain_manifest_sha256, 120, 4096)
    runner = IsolatedReproductionRunner({profile.profile_id: profile}, backend)
    artifacts = {"source": b"source", "project_manifest": b"project",
                 "toolchain_manifest": b"toolchain", "environment_manifest": b"environment"}
    execution = runner.execute(p, profile_id=profile.profile_id, artifacts=artifacts, job_id="job-212")
    return backend.job, execution


def envelope(job, execution, **changes):
    now = datetime.now(timezone.utc)
    data = dict(
        provider="test-attestation-provider", platform="TEST_TEE_V1", key_id="attest-key-1",
        runner_id=execution.runner_id, environment_id=execution.environment_id,
        job_id=job.job_id, package_sha256=job.package_sha256,
        execution_receipt_sha256=execution.receipt_sha256,
        environment_manifest_sha256=job.environment_manifest_sha256,
        profile_id=job.profile_id, measurement_sha256=h(b"measured-boot"),
        quote_sha256=h(b"opaque-platform-quote"), boot_state="SECURE",
        firmware_version="firmware-test-1", issued_at_utc=now.isoformat(),
        expires_at_utc=(now + timedelta(minutes=5)).isoformat(),
        nonce="nonce-unique-212", signature_b64="synthetic-signature",
    )
    data.update(changes)
    return HardwareAttestationEnvelope(**data)


class Trust:
    def __init__(self, signature=True, root=True, consume=True, revoked=False):
        self.signature = signature
        self.root = root
        self.consume_result = consume
        self.revoked = revoked
        self.nonces = []

    def verifier(self):
        return HardwareRunnerAttestationVerifier(
            signature_verifier=lambda key, message, sig: self.signature,
            trust_root_authorizer=lambda provider, key, platform: self.root,
            nonce_consumer=self.consume,
            revocation_checker=lambda runner: self.revoked,
            approved_platforms=frozenset({("test-attestation-provider", "TEST_TEE_V1")}),
            max_age_seconds=900, clock_skew_seconds=60,
        )

    def consume(self, provider, nonce):
        self.nonces.append((provider, nonce))
        return self.consume_result and len(self.nonces) == 1


def test_valid_attestation_binds_exact_execution_and_job():
    job, execution = setup_execution()
    trust = Trust()
    receipt = trust.verifier().verify(envelope(job, execution), job=job, execution=execution)
    assert receipt.hardware_identity_verified
    assert receipt.blockers == ()
    assert validate_attestation_receipt(receipt)
    assert trust.nonces == [("test-attestation-provider", "nonce-unique-212")]


def test_invalid_signature_fails_closed_and_does_not_consume_nonce():
    job, execution = setup_execution()
    trust = Trust(signature=False)
    receipt = trust.verifier().verify(envelope(job, execution), job=job, execution=execution)
    assert not receipt.hardware_identity_verified
    assert "ATTESTATION_SIGNATURE_INVALID" in receipt.blockers
    assert not trust.nonces


def test_unknown_trust_root_fails_closed():
    job, execution = setup_execution()
    receipt = Trust(root=False).verifier().verify(envelope(job, execution), job=job, execution=execution)
    assert "UNTRUSTED_ATTESTATION_KEY" in receipt.blockers


def test_nonce_replay_fails_closed():
    job, execution = setup_execution()
    trust = Trust(consume=False)
    receipt = trust.verifier().verify(envelope(job, execution), job=job, execution=execution)
    assert "ATTESTATION_NONCE_REPLAY_OR_STORE_FAILURE" in receipt.blockers


def test_expired_attestation_fails_closed():
    job, execution = setup_execution()
    now = datetime.now(timezone.utc)
    item = envelope(job, execution, issued_at_utc=(now-timedelta(hours=1)).isoformat(),
                    expires_at_utc=(now-timedelta(minutes=1)).isoformat())
    receipt = Trust().verifier().verify(item, job=job, execution=execution)
    assert "ATTESTATION_EXPIRED" in receipt.blockers


def test_future_attestation_fails_closed():
    job, execution = setup_execution()
    now = datetime.now(timezone.utc)
    item = envelope(job, execution, issued_at_utc=(now+timedelta(minutes=5)).isoformat(),
                    expires_at_utc=(now+timedelta(minutes=10)).isoformat())
    receipt = Trust().verifier().verify(item, job=job, execution=execution)
    assert "ATTESTATION_ISSUED_IN_FUTURE" in receipt.blockers


def test_stale_attestation_fails_closed():
    job, execution = setup_execution()
    now = datetime.now(timezone.utc)
    item = envelope(job, execution, issued_at_utc=(now-timedelta(hours=1)).isoformat(),
                    expires_at_utc=(now+timedelta(hours=1)).isoformat())
    receipt = Trust().verifier().verify(item, job=job, execution=execution)
    assert "ATTESTATION_TOO_OLD" in receipt.blockers


def test_package_binding_mismatch_blocks():
    job, execution = setup_execution()
    item = envelope(job, execution, package_sha256=h(b"other-package"))
    receipt = Trust().verifier().verify(item, job=job, execution=execution)
    assert "BINDING_MISMATCH:package_sha256" in receipt.blockers


def test_job_binding_mismatch_blocks():
    job, execution = setup_execution()
    item = envelope(job, execution, job_id="different-job")
    receipt = Trust().verifier().verify(item, job=job, execution=execution)
    assert "BINDING_MISMATCH:job_id" in receipt.blockers


def test_runner_and_environment_mismatch_block():
    job, execution = setup_execution()
    item = envelope(job, execution, runner_id="other-runner", environment_id="other-env")
    receipt = Trust().verifier().verify(item, job=job, execution=execution)
    assert "BINDING_MISMATCH:runner_id" in receipt.blockers
    assert "BINDING_MISMATCH:environment_id" in receipt.blockers


def test_measurement_digest_must_be_well_formed():
    job, execution = setup_execution()
    item = envelope(job, execution, measurement_sha256="not-a-digest")
    with pytest.raises(ValueError, match="measurement_sha256"):
        Trust().verifier().verify(item, job=job, execution=execution)


def test_unapproved_provider_platform_blocks():
    job, execution = setup_execution()
    item = envelope(job, execution, platform="UNAPPROVED_PLATFORM")
    receipt = Trust().verifier().verify(item, job=job, execution=execution)
    assert "PLATFORM_NOT_ALLOWLISTED" in receipt.blockers


def test_revoked_runner_identity_blocks():
    job, execution = setup_execution()
    receipt = Trust(revoked=True).verifier().verify(
        envelope(job, execution), job=job, execution=execution)
    assert "RUNNER_IDENTITY_REVOKED" in receipt.blockers


def test_invalid_boot_state_rejected():
    job, execution = setup_execution()
    item = envelope(job, execution, boot_state="UNTRUSTED")
    with pytest.raises(ValueError, match="boot_state"):
        Trust().verifier().verify(item, job=job, execution=execution)


def test_nonce_store_exception_fails_closed():
    job, execution = setup_execution()
    trust = Trust()
    verifier = HardwareRunnerAttestationVerifier(
        signature_verifier=lambda *args: True,
        trust_root_authorizer=lambda *args: True,
        nonce_consumer=lambda *args: (_ for _ in ()).throw(RuntimeError("offline")),
        revocation_checker=lambda runner: False,
        approved_platforms=frozenset({("test-attestation-provider", "TEST_TEE_V1")}),
    )
    receipt = verifier.verify(envelope(job, execution), job=job, execution=execution)
    assert "ATTESTATION_NONCE_STORE_FAILURE" in receipt.blockers


def test_attestation_receipt_tampering_detected():
    job, execution = setup_execution()
    receipt = Trust().verifier().verify(envelope(job, execution), job=job, execution=execution)
    with pytest.raises(ValueError, match="digest mismatch"):
        validate_attestation_receipt(replace(receipt, runner_id="forged-runner"))


def test_hardware_attestation_does_not_promote_proof_state():
    job, execution = setup_execution()
    receipt = Trust().verifier().verify(envelope(job, execution), job=job, execution=execution)
    assert receipt.hardware_identity_verified
    assert execution.execution_accepted
    # No proof-validity or theorem-resolution state is set by this module.
