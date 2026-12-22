from datetime import datetime, timezone, timedelta
import hashlib

import pytest

from imia.cross_institutional_reproduction_210 import ReproductionPackage
from imia.isolated_reproduction_runner_211 import (
    BackendResult, IsolatedReproductionRunner, RunnerProfile, validate_receipt,
)

def h(data): return hashlib.sha256(data).hexdigest()

def package():
    return ReproductionPackage(
        package_id="pkg-211", problem_id="riemann_hypothesis", statement_id="RH-v1",
        statement_version=1, statement_sha256=h(b"statement"), candidate_id="candidate-1",
        source_sha256=h(b"source"), project_manifest_sha256=h(b"project"),
        toolchain_manifest_sha256=h(b"toolchain"), environment_manifest_sha256=h(b"environment"),
        expected_result_sha256=h(b"result"),
    )

def artifacts():
    return {"source": b"source", "project_manifest": b"project",
            "toolchain_manifest": b"toolchain", "environment_manifest": b"environment"}

class FakeBackend:
    def __init__(self, **changes): self.changes = changes; self.calls = []
    def dispatch(self, job, inputs):
        self.calls.append((job, inputs))
        now = datetime.now(timezone.utc)
        data = dict(job_id=job.job_id, status="COMPLETED", runner_id="runner-a",
                    environment_id="env-a", environment_manifest_sha256=job.environment_manifest_sha256,
                    started_at_utc=now.isoformat(),
                    completed_at_utc=(now + timedelta(seconds=1)).isoformat(),
                    exit_code=0, timed_out=False, network_disabled=True,
                    isolation_class="CONTAINER_OR_VM", result_bytes=b"result",
                    stdout_bytes=b"ok", stderr_bytes=b"")
        data.update(self.changes)
        return BackendResult(**data)

def make_runner(backend=None):
    p = package()
    profile = RunnerProfile("lean-pinned-v1", p.toolchain_manifest_sha256, 120, 4096)
    return IsolatedReproductionRunner({profile.profile_id: profile}, backend or FakeBackend())

def run(runner=None, **kwargs):
    return (runner or make_runner()).execute(package(), profile_id="lean-pinned-v1",
                                               artifacts=artifacts(), job_id="job-1", **kwargs)

def test_dispatches_exact_package_and_artifact_digests():
    backend = FakeBackend(); runner = make_runner(backend)
    receipt = run(runner)
    assert receipt.execution_accepted
    assert backend.calls[0][0].package_sha256 == package().package_sha256
    assert backend.calls[0][0].artifact_digests

def test_receipt_digest_validates():
    assert validate_receipt(run())

def test_unlisted_profile_rejected_before_dispatch():
    with pytest.raises(ValueError, match="not allowlisted"):
        make_runner().execute(package(), profile_id="arbitrary", artifacts=artifacts(), job_id="j")

def test_toolchain_profile_mismatch_rejected():
    p = package()
    profile = RunnerProfile("other", h(b"other"), 10, 1024)
    runner = IsolatedReproductionRunner({"other": profile}, FakeBackend())
    with pytest.raises(ValueError, match="toolchain"):
        runner.execute(p, profile_id="other", artifacts=artifacts(), job_id="j")

def test_missing_artifact_rejected():
    data = artifacts(); data.pop("source")
    with pytest.raises(ValueError, match="exactly match"):
        make_runner().execute(package(), profile_id="lean-pinned-v1", artifacts=data, job_id="j")

def test_extra_artifact_rejected():
    data = artifacts(); data["extra"] = b"x"
    with pytest.raises(ValueError, match="exactly match"):
        make_runner().execute(package(), profile_id="lean-pinned-v1", artifacts=data, job_id="j")

def test_artifact_digest_mismatch_rejected():
    data = artifacts(); data["source"] = b"tampered"
    with pytest.raises(ValueError, match="digest mismatch"):
        make_runner().execute(package(), profile_id="lean-pinned-v1", artifacts=data, job_id="j")

def test_non_bytes_artifact_rejected():
    data = artifacts(); data["source"] = "source"
    with pytest.raises(ValueError, match="bytes are required"):
        make_runner().execute(package(), profile_id="lean-pinned-v1", artifacts=data, job_id="j")

def test_network_isolation_not_confirmed_blocks():
    receipt = run(make_runner(FakeBackend(network_disabled=False)))
    assert not receipt.execution_accepted
    assert "NETWORK_ISOLATION_NOT_CONFIRMED" in receipt.blockers

def test_nonzero_exit_blocks():
    receipt = run(make_runner(FakeBackend(exit_code=2)))
    assert not receipt.execution_accepted

def test_timeout_blocks():
    receipt = run(make_runner(FakeBackend(status="TIMED_OUT", timed_out=True, exit_code=None)))
    assert "EXECUTION_TIMED_OUT" in receipt.blockers

def test_result_digest_mismatch_blocks():
    receipt = run(make_runner(FakeBackend(result_bytes=b"different")))
    assert "EXPECTED_RESULT_DIGEST_MISMATCH" in receipt.blockers

def test_environment_manifest_mismatch_blocks():
    receipt = run(make_runner(FakeBackend(environment_manifest_sha256=h(b"other"))))
    assert "ENVIRONMENT_MANIFEST_MISMATCH" in receipt.blockers

def test_isolation_class_mismatch_blocks():
    receipt = run(make_runner(FakeBackend(isolation_class="HOST")))
    assert "ISOLATION_CLASS_MISMATCH" in receipt.blockers

def test_job_id_mismatch_blocks():
    receipt = run(make_runner(FakeBackend(job_id="other")))
    assert "BACKEND_JOB_ID_MISMATCH" in receipt.blockers

def test_output_limit_blocks():
    receipt = run(make_runner(FakeBackend(stdout_bytes=b"x" * 5000)))
    assert receipt.stdout_truncated
    assert "OUTPUT_LIMIT_EXCEEDED" in receipt.blockers

def test_invalid_time_order_blocks():
    now = datetime.now(timezone.utc)
    receipt = run(make_runner(FakeBackend(started_at_utc=now.isoformat(),
                                          completed_at_utc=(now-timedelta(seconds=1)).isoformat())))
    assert "EXECUTION_TIME_ORDER_INVALID" in receipt.blockers

def test_invalid_timestamp_blocks():
    receipt = run(make_runner(FakeBackend(started_at_utc="not-a-time")))
    assert "EXECUTION_TIMESTAMP_INVALID" in receipt.blockers

def test_receipt_tampering_detected():
    from dataclasses import replace
    receipt = run()
    with pytest.raises(ValueError, match="digest mismatch"):
        validate_receipt(replace(receipt, runner_id="forged"))

def test_backend_result_type_checked():
    class Bad:
        def dispatch(self, job, inputs): return {"status": "COMPLETED"}
    with pytest.raises(ValueError, match="invalid result type"):
        run(make_runner(Bad()))

def test_backend_output_type_checked():
    receipt = run(make_runner(FakeBackend(stdout_bytes="not bytes")))
    assert not receipt.execution_accepted
    assert any(x.startswith("BACKEND_OUTPUT_INVALID") for x in receipt.blockers)

def test_runner_identity_required():
    receipt = run(make_runner(FakeBackend(runner_id="")))
    assert "RUNNER_OR_ENVIRONMENT_ID_MISSING" in receipt.blockers

def test_profile_bounds():
    with pytest.raises(ValueError):
        RunnerProfile("bad", h(b"x"), 0, 100).validate()

def test_package_binding_is_preserved():
    receipt = run()
    assert receipt.package_sha256 == package().package_sha256
    assert receipt.problem_id == package().problem_id

def test_success_is_not_proof_acceptance():
    receipt = run()
    assert receipt.execution_accepted
    assert receipt.status == "COMPLETED"
