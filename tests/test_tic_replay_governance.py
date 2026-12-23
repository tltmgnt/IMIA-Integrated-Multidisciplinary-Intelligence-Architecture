from hashlib import sha256

import pytest

from imia.tic_finding import TICFinding, canonical_finding_digest
from imia.tic_replay_governance import (
    BackendEnvironment, TICBackendRegistry, TICReplayAuditLedger,
    ReplayAuditRecord, read_retained_tic_dataset, retain_tic_dataset,
    run_governed_tic_replay,
)


def backend():
    return BackendEnvironment(
        "backend-1", "fixture-backend", "1.0", "CPython 3.12",
        "linux-x86_64", sha256(b"deps-lock").hexdigest(), "test-author",
        "2026-12-23T12:00:00Z", executable_sha256=sha256(b"runner").hexdigest())


def make_finding(data, config):
    payload = {"answer": 42}
    return TICFinding(
        "finding-1", "2026-12-23T12:00:00Z", "observed", "target",
        "dataset-1", sha256(data).hexdigest(), ("obs-1",),
        {"metric": "euclidean", "construction": "vietoris-rips", "max_dimension": 1},
        {"name": "fixture-backend", "version": "1.0"},
        {"payload": payload, "output_sha256": canonical_finding_digest(payload)},
        {"status": "UNKNOWN", "details": None}, ("dataset-1", "obs-1"),
        provenance={"configuration_sha256": canonical_finding_digest(config)})


def runner(data, filtration, config):
    return {"answer": 42}


def make_artifact(tmp_path):
    data = b"retained TIC dataset"
    source = tmp_path / "source.bin"
    source.write_bytes(data)
    store = tmp_path / "store"
    artifact = retain_tic_dataset(
        source, store, artifact_id="artifact-1",
        source_url="https://example.org/dataset", source_revision="commit-abc")
    return data, store, artifact


def test_content_addressed_retention_round_trip(tmp_path):
    data, store, artifact = make_artifact(tmp_path)
    assert read_retained_tic_dataset(artifact, store) == data


def test_tampered_retained_bytes_fail_closed(tmp_path):
    data, store, artifact = make_artifact(tmp_path)
    path = store / "sha256" / artifact["sha256"][:2] / artifact["sha256"]
    path.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="integrity"):
        read_retained_tic_dataset(artifact, store)


def test_backend_registry_requires_environment_digest():
    invalid = BackendEnvironment(
        "bad", "backend", "1", "runtime", "platform", "not-a-digest",
        "author", "2026-12-23T12:00:00Z")
    with pytest.raises(ValueError, match="invalid backend environment"):
        TICBackendRegistry().register(invalid)


def test_backend_registry_rejects_duplicate_ids():
    registry = TICBackendRegistry()
    registry.register(backend())
    with pytest.raises(ValueError, match="already registered"):
        registry.register(backend())


def test_governed_replay_links_artifact_backend_and_audit(tmp_path):
    data, store, artifact = make_artifact(tmp_path)
    config = {"threshold": 1}
    finding = make_finding(data, config)
    registry = TICBackendRegistry()
    registry.register(backend())
    ledger = TICReplayAuditLedger()
    result = run_governed_tic_replay(
        finding, artifact, store, config, registry, "backend-1",
        runner, ledger, replay_id="replay-1",
        started_at="2026-12-23T12:01:00Z",
        completed_at="2026-12-23T12:01:01Z")
    assert result["replay"]["status"] == "REPRODUCED"
    assert result["audit_entry"]["record"]["artifact_id"] == "artifact-1"
    assert result["audit_ledger_verification"]["valid"]
    assert result["scientific_truth_established"] is False


def test_unregistered_backend_blocks_before_replay(tmp_path):
    data, store, artifact = make_artifact(tmp_path)
    config = {"threshold": 1}
    with pytest.raises(KeyError, match="unregistered backend"):
        run_governed_tic_replay(
            make_finding(data, config), artifact, store, config,
            TICBackendRegistry(), "missing", runner, TICReplayAuditLedger(),
            replay_id="r", started_at="a", completed_at="b")


def test_audit_ledger_rejects_duplicate_replay_ids():
    digest = sha256(b"x").hexdigest()
    record = ReplayAuditRecord("r", "f", digest, "a", digest, digest,
                               "b", digest, "start", "end", "REPRODUCED", digest)
    ledger = TICReplayAuditLedger()
    ledger.append(record)
    with pytest.raises(ValueError, match="already recorded"):
        ledger.append(record)


def test_audit_ledger_detects_modified_entry():
    digest = sha256(b"x").hexdigest()
    record = ReplayAuditRecord("r", "f", digest, "a", digest, digest,
                               "b", digest, "start", "end", "REPRODUCED", digest)
    ledger = TICReplayAuditLedger()
    ledger.append(record)
    ledger._records[0]["record"]["outcome"] = "DIVERGED"
    assert not ledger.verify()["valid"]
