from hashlib import sha256
from imia.tic_finding import TICFinding, canonical_finding_digest
from imia.tic_replay import replay_tic_finding

def make_finding(dataset, config):
    payload = {"intervals": [[0.0, 1.0]]}
    return TICFinding("f-replay", "2026-12-23T12:00:00Z", "observed", "target",
        "dataset", sha256(dataset).hexdigest(), ("obs",),
        {"metric": "euclidean", "construction": "vietoris-rips", "max_dimension": 1},
        {"name": "fixture-backend", "version": "1.0"},
        {"payload": payload, "output_sha256": canonical_finding_digest(payload)},
        {"status": "UNKNOWN", "details": None}, ("dataset", "obs", "source"),
        provenance={"configuration_sha256": canonical_finding_digest(config)})

def runner(data, filtration, config):
    return {"intervals": [[0.0, 1.0]]}

def test_exact_replay_matches_recorded_output():
    data, config = b"retained dataset", {"threshold": 1.5}
    result = replay_tic_finding(make_finding(data, config), data, config,
        {"name": "fixture-backend", "version": "1.0"}, runner)
    assert result["status"] == "REPRODUCED" and result["output_matches"]

def test_dataset_mismatch_blocks_replay():
    data, config = b"original", {"threshold": 1.5}
    result = replay_tic_finding(make_finding(data, config), b"changed", config,
        {"name": "fixture-backend", "version": "1.0"}, runner)
    assert result["status"] == "REPLAY_BLOCKED"

def test_configuration_mismatch_blocks_replay():
    data, config = b"retained dataset", {"threshold": 1.5}
    result = replay_tic_finding(make_finding(data, config), data, {"threshold": 2.0},
        {"name": "fixture-backend", "version": "1.0"}, runner)
    assert result["status"] == "REPLAY_BLOCKED"

def test_backend_mismatch_blocks_replay():
    data, config = b"retained dataset", {"threshold": 1.5}
    result = replay_tic_finding(make_finding(data, config), data, config,
        {"name": "fixture-backend", "version": "2.0"}, runner)
    assert result["status"] == "REPLAY_BLOCKED"

def test_different_output_is_diverged():
    data, config = b"retained dataset", {"threshold": 1.5}
    result = replay_tic_finding(make_finding(data, config), data, config,
        {"name": "fixture-backend", "version": "1.0"}, lambda *_: {"intervals": []})
    assert result["status"] == "DIVERGED" and not result["output_matches"]

def test_runner_exception_is_reported():
    data, config = b"retained dataset", {"threshold": 1.5}
    def fail(*_):
        raise RuntimeError("backend unavailable")
    result = replay_tic_finding(make_finding(data, config), data, config,
        {"name": "fixture-backend", "version": "1.0"}, fail)
    assert result["status"] == "REPLAY_FAILED"
