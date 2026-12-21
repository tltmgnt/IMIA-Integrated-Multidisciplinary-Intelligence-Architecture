import copy
import pytest
from imia.agent_runtime import Proposal, RunResult
from imia.evidence import EvidenceRecord
from imia.review_gate import ReviewDecision
from imia.integrated_workflow import ReproductionRecord
from imia.scientific_ledger import build_bundle, replay_bundle, save_bundle, load_bundle, claim_key


def example():
    e = EvidenceRecord.now(evidence_id="e1", source_id="s1", locator="table",
                           evidence_type="observation", method="measurement")
    run = RunResult((Proposal("hypothesis", "A testable claim", ("e1",)),), True)
    review = ReviewDecision(0, "reviewer", "Reviewed measurement", ("e1",), True)
    rep = ReproductionRecord("r1", "proposal-0", "investigator", "repeat",
                             ("e1",), "successful")
    return run, (e,), (review,), (rep,)


def test_round_trip(tmp_path):
    run, evidence, reviews, reps = example()
    bundle, c = build_bundle("run-a", run, evidence, reviews, "agent", reps)
    path = tmp_path / "ledger.json"
    save_bundle(path, bundle)
    loaded, restored = load_bundle(path)
    assert loaded == bundle
    assert restored.history() == c.history()
    assert restored.claim("proposal-0")["status"] == "reproduced"
    assert claim_key("run-a", 0) != claim_key("run-b", 0)


def test_modified_history_rejected():
    run, evidence, reviews, reps = example()
    bundle, _ = build_bundle("run-a", run, evidence, reviews, "agent", reps)
    altered = copy.deepcopy(bundle)
    altered["events"][0]["actor"] = "other"
    with pytest.raises(ValueError):
        replay_bundle(altered)


def test_duplicate_reproduction_and_unknown_evidence():
    run, evidence, reviews, reps = example()
    with pytest.raises(ValueError):
        build_bundle("run-a", run, evidence, reviews, "agent", reps + reps)
    with pytest.raises(ValueError):
        build_bundle("run-a", run, (), reviews, "agent", reps)
    with pytest.raises(ValueError):
        claim_key("bad/id", 0)


def test_schema_version_rejected():
    with pytest.raises(ValueError):
        replay_bundle({"schema_version": 99})
