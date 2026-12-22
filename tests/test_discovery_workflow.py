import hashlib
import json
import pytest
from imia.discovery_workflow import run, replay, repair_candidate
from imia.bounded_discovery import ReviewRegistry, benchmark
from imia.proof_review import record_review


def package():
    p = {"schema": "imia.proof-handoff.v1", "candidate_proof": "test"}
    raw = json.dumps(p, sort_keys=True, separators=(",", ":"))
    return {"payload": p, "sha256": hashlib.sha256(raw.encode()).hexdigest()}


def test_discovery_replay_and_repair():
    result = run([1, 2, 1], degree=2, bound=2)
    assert result["payload"]["status"] == "VERIFIED_IDENTITY"
    assert replay(result)
    result["payload"]["lhs"][0] = 99
    assert not replay(result)
    repaired = repair_candidate([0, 1], [0])
    assert repaired["witness"] is not None
    assert repaired["repair"]["verification"]["valid"]


def test_sampling_is_not_proof():
    result = run([0, -1, 0, 1], degree=0, bound=0, points=(-1, 0, 1))
    assert result["payload"]["sample_survivors"]
    assert result["payload"]["status"] == "UNRESOLVED"
    assert not result["payload"]["sample_survivors"][0]["verification"]["valid"]
    assert benchmark()["cases"]


def test_persistent_review(tmp_path):
    p = package()
    path = str(tmp_path / "reviews.db")
    reg = ReviewRegistry(path)
    assert reg.state(p) == "UNREVIEWED"
    review = record_review(p, reviewer="R", author="A", decision="ACCEPTED",
                           rationale="checked", evidence=["notes"])
    reg.append(p, review)
    reg.close()
    reg = ReviewRegistry(path)
    assert reg.state(p) == "ACCEPTED"
    other = package()
    other["payload"]["candidate_proof"] = "changed"
    with pytest.raises(ValueError):
        reg.append(other, review)
    reg.close()


def test_budget():
    with pytest.raises(ValueError):
        run([1], degree=5, bound=10)
