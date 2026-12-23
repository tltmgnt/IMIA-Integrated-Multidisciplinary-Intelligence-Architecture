import pytest
from imia.evidence_registry import Registry, Experiment
from imia.provenance_ledger import ProvenanceLedger


@pytest.fixture
def setup(tmp_path):
    registry = Registry(str(tmp_path / "registry.sqlite"))
    registry.add(Experiment("original", "solver", "1", "input", "result", "scope"))
    registry.add(Experiment("repeat", "solver", "1", "input", "result", "scope", "original"))
    ledger = ProvenanceLedger(registry)
    yield registry, ledger
    registry.close()


def add(ledger, experiment, executor, org, env, code, deps, attestation):
    return ledger.record(experiment, executor, org, env, code, deps, attestation)


def test_distinct_provenance_assessed_within_recorded_dimensions(setup):
    _, ledger = setup
    add(ledger, "original", "exec-a", "org-a", "env-a", "code-a", "deps-a", "att-a")
    add(ledger, "repeat", "exec-b", "org-b", "env-b", "code-b", "deps-b", "att-b")
    result = ledger.assess_independence("original", "repeat")
    assert result.status == "INDEPENDENT_WITHIN_RECORDED_DIMENSIONS"
    assert ledger.verify_chain()


def test_shared_dependency_is_conservatively_not_independent(setup):
    _, ledger = setup
    add(ledger, "original", "exec-a", "org-a", "env-a", "code-a", "shared", "att-a")
    add(ledger, "repeat", "exec-b", "org-b", "env-b", "code-b", "shared", "att-b")
    result = ledger.assess_independence("original", "repeat")
    assert result.status == "NOT_INDEPENDENT"
    assert "same dependency digest" in result.reasons


def test_missing_provenance_is_insufficient(setup):
    _, ledger = setup
    assert ledger.assess_independence("original", "repeat").status == "INSUFFICIENT_PROVENANCE"


def test_incomplete_provenance_rejected(setup):
    _, ledger = setup
    with pytest.raises(ValueError):
        add(ledger, "original", "exec-a", "org-a", "env-a", "code-a", "", "att-a")


def test_duplicate_experiment_provenance_rejected(setup):
    _, ledger = setup
    add(ledger, "original", "exec-a", "org-a", "env-a", "code-a", "deps-a", "att-a")
    with pytest.raises(Exception):
        add(ledger, "original", "exec-b", "org-b", "env-b", "code-b", "deps-b", "att-b")


def test_chain_tampering_detected(setup):
    registry, ledger = setup
    add(ledger, "original", "exec-a", "org-a", "env-a", "code-a", "deps-a", "att-a")
    with registry.db:
        registry.db.execute("UPDATE provenance_events SET organization='altered' WHERE experiment_id='original'")
    assert not ledger.verify_chain()
    assert ledger.assess_independence("original", "repeat").status == "INTEGRITY_FAILURE"


def test_nonmatching_evidence_cannot_be_assessed(tmp_path):
    registry = Registry(str(tmp_path / "other.sqlite"))
    registry.add(Experiment("a", "solver", "1", "input", "x", "scope"))
    registry.add(Experiment("b", "solver", "1", "input", "y", "scope", "a"))
    ledger = ProvenanceLedger(registry)
    assert ledger.assess_independence("a", "b").status == "EVIDENCE_NOT_AGREED"
    registry.close()
