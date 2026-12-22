import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("bridge", Path("scripts/build_millennium_obligations.py"))
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


def fixture_tasks(tmp_path):
    tasks = []
    for i in range(6):
        problem = f"p{i}"
        digest = "a" * 64
        payload = json.dumps({"problem_id": problem, "source_sha256": digest,
                              "status": "EXTRACTED_UNREVIEWED"}).encode()
        name = problem + ".json"
        (tmp_path / name).write_bytes(payload)
        tasks.append({"problem_id": problem, "source_sha256": digest,
                      "extraction_file": name, "extraction_sha256": hashlib.sha256(payload).hexdigest(),
                      "status": "REVIEW_REQUIRED"})
    path = tmp_path / "review_tasks.json"
    path.write_text(json.dumps({"schema": "imia.millennium.statement-review.v1", "tasks": tasks}))
    return path


def test_build_review_only(tmp_path):
    result = bridge.build(fixture_tasks(tmp_path), tmp_path / "out.json")
    assert len(result["obligations"]) == 6
    assert all(x["state"] == "REVIEW_REQUIRED" for x in result["obligations"])
    assert result["proof_validity"] == "NOT_ASSESSED"


def test_tampered_extraction(tmp_path):
    path = fixture_tasks(tmp_path)
    (tmp_path / "p0.json").write_text("{}")
    with pytest.raises(ValueError, match="digest mismatch"):
        bridge.build(path, tmp_path / "out.json")


def test_reject_incomplete_set(tmp_path):
    path = fixture_tasks(tmp_path)
    data = json.loads(path.read_text())
    data["tasks"].pop()
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="six distinct"):
        bridge.build(path, tmp_path / "out.json")
