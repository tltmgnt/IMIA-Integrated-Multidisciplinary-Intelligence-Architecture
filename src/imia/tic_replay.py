"""Deterministic replay contract for retained TIC findings."""
from __future__ import annotations
from hashlib import sha256
from typing import Any, Callable
from imia.tic_finding import TICFinding, canonical_finding_digest

ReplayRunner = Callable[[bytes, dict[str, Any], dict[str, Any]], Any]

def replay_tic_finding(finding: TICFinding, dataset_bytes: bytes,
                       configuration: dict[str, Any],
                       backend_identity: dict[str, str],
                       runner: ReplayRunner) -> dict[str, Any]:
    """Replay from exact retained bytes/config and compare output identity."""
    if not isinstance(finding, TICFinding):
        raise TypeError("finding must be a TICFinding")
    if not isinstance(dataset_bytes, bytes):
        raise TypeError("dataset_bytes must be bytes")
    if not isinstance(configuration, dict):
        raise TypeError("configuration must be an object")
    if not isinstance(backend_identity, dict) or not all(
        isinstance(backend_identity.get(k), str) and backend_identity[k]
        for k in ("name", "version")):
        raise ValueError("backend_identity must declare name and version")
    if not callable(runner):
        raise TypeError("runner must be callable")
    errors = finding.validate()
    if errors:
        return {"status": "REPLAY_BLOCKED", "errors": errors,
                "scientific_truth_established": False}
    dataset_digest = sha256(dataset_bytes).hexdigest()
    if dataset_digest != finding.dataset_sha256:
        return {"status": "REPLAY_BLOCKED",
                "errors": ["retained dataset bytes do not match finding.dataset_sha256"],
                "scientific_truth_established": False}
    config_digest = canonical_finding_digest(configuration)
    if finding.provenance.get("configuration_sha256") != config_digest:
        return {"status": "REPLAY_BLOCKED",
                "errors": ["configuration digest missing or does not match finding provenance"],
                "scientific_truth_established": False}
    if backend_identity != {"name": finding.backend.get("name"),
                            "version": finding.backend.get("version")}:
        return {"status": "REPLAY_BLOCKED",
                "errors": ["backend identity does not match recorded backend name/version"],
                "scientific_truth_established": False}
    try:
        payload = runner(dataset_bytes, dict(finding.filtration), configuration)
        replay_digest = canonical_finding_digest(payload)
    except Exception as exc:
        return {"status": "REPLAY_FAILED",
                "errors": [f"replay runner failed: {type(exc).__name__}: {exc}"],
                "scientific_truth_established": False}
    recorded_digest = finding.result.get("output_sha256")
    matches = replay_digest == recorded_digest and payload == finding.result.get("payload")
    return {"status": "REPRODUCED" if matches else "DIVERGED",
            "finding_id": finding.finding_id, "dataset_sha256": dataset_digest,
            "configuration_sha256": config_digest, "backend": dict(backend_identity),
            "recorded_output_sha256": recorded_digest,
            "replayed_output_sha256": replay_digest, "output_matches": matches,
            "scientific_truth_established": False}
