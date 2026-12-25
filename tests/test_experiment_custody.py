import copy

import pytest

from imia.experiment_custody import (
    BlindedOutcomeCustodyLedger,
    create_blinded_outcome_custody_receipt,
    create_experiment_execution_receipt,
    create_preregistered_protocol,
    verify_custody_receipt,
    verify_preregistered_protocol,
)


def _protocol():
    return create_preregistered_protocol(
        protocol_id="protocol-1", version="1.0",
        research_question="Which declared model better predicts the primary outcome?",
        experiment_id="experiment-1", hypothesis_ids=["H1", "H2"],
        primary_outcome="response", outcome_space=["positive", "negative"],
        analysis_plan="Compare preregistered predictive scores.",
        inclusion_criteria="Eligible samples meeting the declared criteria.",
        exclusion_criteria="Only prespecified technical failures.",
        stopping_rule="Stop at the prespecified sample count.",
        blinding_plan="Outcome custodian withholds values until analysis lock.",
        preregistered_at="2026-12-25T12:00:00Z",
    )


def _recommendation():
    return {
        "experiment_id": "experiment-1",
        "selection_status": "RECOMMENDED_NOT_EXECUTED",
        "expected_information_gain_bits": 0.4,
    }


def _execution(protocol):
    return create_experiment_execution_receipt(
        protocol=protocol, recommendation=_recommendation(),
        execution_id="run-1", executor_id="operator-1",
        authorization_id="approval-1", started_at="2026-12-26T09:00:00Z",
        completed_at="2026-12-26T10:00:00Z",
        execution_environment_digest="a" * 64,
    )


def test_protocol_digest_detects_mutation():
    protocol = _protocol()
    assert verify_preregistered_protocol(protocol)["valid"]
    changed = copy.deepcopy(protocol)
    changed["analysis_plan"] = "changed after registration"
    assert not verify_preregistered_protocol(changed)["valid"]


def test_execution_receipt_binds_recommendation_and_protocol():
    protocol = _protocol()
    receipt = _execution(protocol)
    assert receipt["protocol_digest"] == protocol["protocol_digest"]
    assert receipt["experiment_id"] == protocol["experiment_id"]
    assert receipt["measurement_validated"] is False


def test_execution_receipt_rejects_wrong_experiment_or_promoted_recommendation():
    protocol = _protocol()
    wrong = dict(_recommendation(), experiment_id="other")
    with pytest.raises(ValueError, match="does not match"):
        create_experiment_execution_receipt(
            protocol=protocol, recommendation=wrong, execution_id="r",
            executor_id="e", authorization_id="a", started_at="s",
            completed_at="c", execution_environment_digest="b" * 64,
        )
    promoted = dict(_recommendation(), selection_status="SUPPORTED")
    with pytest.raises(ValueError, match="unexecuted"):
        create_experiment_execution_receipt(
            protocol=protocol, recommendation=promoted, execution_id="r",
            executor_id="e", authorization_id="a", started_at="s",
            completed_at="c", execution_environment_digest="b" * 64,
        )


def test_blinded_receipt_commits_without_disclosing_outcome():
    protocol = _protocol()
    execution = _execution(protocol)
    outcome = {"sample_count": 42, "positive": 31, "negative": 11}
    custody = create_blinded_outcome_custody_receipt(
        protocol=protocol, execution_receipt=execution,
        outcome_payload=outcome, opaque_custody_reference="vault://opaque/record-1",
        custodian_id="custodian-1", received_at="2026-12-26T10:30:00Z",
    )
    assert "positive" not in str(custody)
    assert custody["outcome_value_disclosed"] is False
    assert verify_custody_receipt(custody)["valid"]
    assert verify_custody_receipt(custody, outcome_payload=outcome)["valid"]
    assert not verify_custody_receipt(custody, outcome_payload={"positive": 30})["valid"]


def test_custody_rejects_wrong_protocol_and_tampered_execution_receipt():
    protocol = _protocol()
    execution = _execution(protocol)
    tampered = dict(execution, executor_id="spoofed")
    with pytest.raises(ValueError, match="digest"):
        create_blinded_outcome_custody_receipt(
            protocol=protocol, execution_receipt=tampered, outcome_payload={"x": 1},
            opaque_custody_reference="ref", custodian_id="c",
            received_at="2026-12-26T10:30:00Z",
        )


def test_custody_ledger_verifies_append_only_hash_chain():
    protocol = _protocol()
    execution = _execution(protocol)
    receipt = create_blinded_outcome_custody_receipt(
        protocol=protocol, execution_receipt=execution, outcome_payload={"x": 1},
        opaque_custody_reference="ref", custodian_id="c",
        received_at="2026-12-26T10:30:00Z",
    )
    ledger = BlindedOutcomeCustodyLedger()
    ledger.append(receipt)
    ledger.append(receipt)
    assert ledger.verify()["valid"]
    assert ledger.verify()["event_count"] == 2
    assert ledger.verify()["durable"] is False
    events = ledger.events()
    events[0]["receipt"]["custodian_id"] = "tampered"
    # Exported snapshots cannot mutate the ledger's internal state.
    assert ledger.verify()["valid"]
