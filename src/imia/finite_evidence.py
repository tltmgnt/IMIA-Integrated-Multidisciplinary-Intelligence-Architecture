"""Content-addressed persistence for finite review reports."""
import hashlib
import json
from pathlib import Path


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def make_evidence(report):
    """Snapshot a report as JSON; digest detects changes, not false claims."""
    payload = json.loads(_encode(report))
    if not isinstance(payload, dict) or not payload.get("candidate_id"):
        raise ValueError("candidate_id required")
    if not isinstance(payload.get("finite_check"), dict):
        raise ValueError("finite_check required")
    return {"schema": "finite-evidence-v1", "sha256": hashlib.sha256(
        _encode(payload)).hexdigest(), "report": payload}


def verify_evidence(record):
    """Validate schema and content digest; does not authenticate the author."""
    if not isinstance(record, dict) or record.get("schema") != "finite-evidence-v1":
        raise ValueError("unsupported evidence schema")
    expected = make_evidence(record["report"])
    if record != expected:
        raise ValueError("evidence integrity mismatch")
    return expected


def write_evidence(directory, report):
    """Write a content-addressed JSON artifact; return its path."""
    record = make_evidence(report)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (record["sha256"] + ".json")
    path.write_bytes(_encode(record) + b"\n")
    return path


def read_evidence(path):
    path = Path(path)
    record = verify_evidence(json.loads(path.read_text(encoding="utf-8")))
    if path.name != record["sha256"] + ".json":
        raise ValueError("filename digest mismatch")
    return record
