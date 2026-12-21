import pytest
from imia.agent_runtime import Proposal, RunResult
from imia.evidence import EvidenceRecord
from imia.review_gate import ReviewDecision
from imia.integrated_workflow import integrate, record_reproduction, ReproductionRecord


def fixture_data():
    e = EvidenceRecord.now(evidence_id="e1", source_id="s1", locator="table 1",
                           evidence_type="observation", method="measurement")
    run = RunResult((Proposal("hypothesis", "A testable claim", ("e1",)),), True)
    review = ReviewDecision(0, "reviewer", "Reviewed measurement", ("e1",), True)
    return e, run, review


def test_integrated_replay(tmp_path):
    e, run, review = fixture_data()
    c = integrate(run, (e,), (review,), "agent")
    assert c.claim("proposal-0")["status"] == "supported"
    record = ReproductionRecord("r1", "proposal-0", "investigator", "repeat",
                                ("e1",), "successful")
    record_reproduction(c, record, {"e1"})
    assert c.claim("proposal-0")["status"] == "reproduced"
    path = tmp_path / "memory.json"
    c.save(path)
    assert type(c).load(path).history() == c.history()


def test_unreviewed_stays_proposed():
    e, run, _ = fixture_data()
    c = integrate(run, (e,), (), "agent")
    assert c.claim("proposal-0")["status"] == "proposed"


def test_unknown_evidence_and_incomplete_run():
    e, run, review = fixture_data()
    with pytest.raises(ValueError):
        integrate(run, (), (review,), "agent")
    with pytest.raises(ValueError):
        integrate(RunResult(run.proposals, False), (e,), (), "agent")
    with pytest.raises(ValueError):
        integrate(run, (e, e), (review,), "agent")


def test_reproduction_requires_supported_claim_and_registered_evidence():
    e, run, review = fixture_data()
    c = integrate(run, (e,), (), "agent")
    record = ReproductionRecord("r1", "proposal-0", "investigator", "repeat",
                                ("e1",), "successful")
    with pytest.raises(ValueError):
        record_reproduction(c, record, {"e1"})
    c = integrate(run, (e,), (review,), "agent")
    with pytest.raises(ValueError):
        record_reproduction(c, record, set())
    assert c.claim("proposal-0")["status"] == "supported"
