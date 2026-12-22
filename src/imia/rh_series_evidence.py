"""Replay exact zeta-series computations without certifying a proof."""
import hashlib
import json
from imia.rh_series_research import series_bound

SCHEMA = "imia.rh.series-evidence.v1"


def _digest(payload):
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=True, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def make_series_evidence(candidate_id, k, n):
    """Bind a computation to an explicit candidate identifier (not a proof)."""
    if not isinstance(candidate_id, str) or not candidate_id.strip():
        raise ValueError("nonempty candidate ID required")
    result = series_bound(k, n)
    payload = {"schema": SCHEMA, "candidate_id": candidate_id,
               "result": result, "proof_validity": "NOT_ASSESSED",
               "scope": "integer k >= 2; outside critical strip"}
    return {"payload": payload, "sha256": _digest(payload)}


def replay_series_evidence(record, expected_candidate_id):
    """Check integrity, candidate identity and deterministic recomputation."""
    if not isinstance(record, dict) or set(record) != {"payload", "sha256"}:
        raise ValueError("invalid evidence envelope")
    payload = record["payload"]
    if not isinstance(payload, dict) or set(payload) != {
        "schema", "candidate_id", "result", "proof_validity", "scope"
    }:
        raise ValueError("invalid evidence payload")
    if payload["schema"] != SCHEMA or payload["candidate_id"] != expected_candidate_id:
        raise ValueError("schema or candidate mismatch")
    if _digest(payload) != record["sha256"]:
        raise ValueError("evidence digest mismatch")
    result = payload["result"]
    if not isinstance(result, dict) or "k" not in result or "n" not in result:
        raise ValueError("invalid result")
    fresh = make_series_evidence(expected_candidate_id, result["k"], result["n"])
    return {"matches": fresh == record, "original_sha256": record["sha256"],
            "replayed_sha256": fresh["sha256"], "proof_validity": "NOT_ASSESSED"}
