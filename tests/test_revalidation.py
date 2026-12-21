import json
import pytest
from imia.dependency_impact import DependencyGraph
from imia.evidence import EvidenceRecord
from imia.evidence_assessment import Assessment
from imia.revalidation import RevalidationQueue
from imia.tect_controller import Controller


def setup_queue():
    controller = Controller()
    for cid in ("claim-a", "claim-b"):
        controller.propose(cid, cid, "author")
        controller.transition(cid, "under_review", "reviewer", "initial")
        controller.transition(cid, "supported", "reviewer", "initially supported", ["old"])
    graph = DependencyGraph(["source", "a", "b"],
                            [("source", "a"), ("a", "b")])
    queue = RevalidationQueue(graph, ["source"], controller,
                              {"a": "claim-a", "b": "claim-b"}, "integrity-monitor")
    return queue, controller


def evidence(claim_id):
    record = EvidenceRecord("new-" + claim_id, "source", "local:1", "measurement",
                            "2026-01-01T00:00:00Z", "manual")
    assessment = Assessment(claim_id, record.evidence_id, "independent-reviewer",
                            "supports", "Reviewed updated evidence")
    return [record], [assessment]


def test_dependency_ordered_revalidation():
    queue, controller = setup_queue()
    assert queue.ready() == ["a"]
    with pytest.raises(ValueError):
        queue.complete("b", "author", *evidence("claim-b"), "supported",
                       "independent-reviewer", "reviewed")
    queue.complete("a", "author", *evidence("claim-a"), "supported",
                   "independent-reviewer", "reviewed")
    assert controller.claim("claim-a")["status"] == "supported"
    assert queue.ready() == ["b"]
    queue.complete("b", "author", *evidence("claim-b"), "supported",
                   "independent-reviewer", "reviewed")
    assert controller.claim("claim-b")["status"] == "supported"
    assert queue.ready() == []


def test_unsuccessful_prerequisite_blocks_downstream():
    queue, _ = setup_queue()
    queue.complete("a", "author", *evidence("claim-a"), "inconclusive",
                   "independent-reviewer", "insufficient")
    assert queue.ready() == []
    assert queue.tasks["b"].status == "pending"


def test_snapshot_persistence(tmp_path):
    queue, _ = setup_queue()
    path = tmp_path / "queue.json"
    queue.save(path)
    data = json.loads(path.read_text())
    assert data == queue.snapshot()
    assert data["schema_version"] == 1
    assert [t["node_id"] for t in data["tasks"]] == ["a", "b"]


def test_unknown_task_and_invalid_reviewer():
    queue, _ = setup_queue()
    with pytest.raises(ValueError):
        queue.complete("unknown", "author", [], [], "supported", "reviewer", "x")
    with pytest.raises(ValueError):
        queue.complete("a", "author", *evidence("claim-a"), "supported",
                       "author", "self review")
    assert queue.ready() == ["a"]
