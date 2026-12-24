import copy

import pytest

from imia.numerical_evidence_receipts import create_refinement_evidence
from imia.numerical_evidence_replay import replay_refinement_evidence

SOURCE = "a" * 64


def _fixture():
    inputs = [{"n": 16}, {"n": 32}, {"n": 64}]
    outputs = [{"energy": 1.2}, {"energy": 1.1}, {"energy": 1.05}]
    receipt = create_refinement_evidence(
        problem_id="navier-stokes",
        method_id="finite-fourier-diagnostic",
        metric_name="energy",
        resolution_labels=["N16", "N32", "N64"],
        metric_values=[1.2, 1.1, 1.05],
        input_snapshots=inputs,
        output_snapshots=outputs,
    )
    return receipt, inputs, outputs


def _replay(receipt, inputs, runner):
    return replay_refinement_evidence(
        receipt,
        input_snapshots=inputs,
        runner=runner,
        runner_id="test-runner",
        runner_source_sha256=SOURCE,
        runtime_id="pytest-python",
    )


def test_all_frozen_outputs_replay_match():
    receipt, inputs, outputs = _fixture()
    result = _replay(receipt, inputs, lambda item: outputs[inputs.index(item)])
    assert result["outcome"] == "REPLAY_MATCH"
    assert [row["outcome"] for row in result["execution_results"]] == [
        "REPLAY_MATCH", "REPLAY_MATCH", "REPLAY_MATCH"
    ]
    assert result["independent_reproduction"] is False
    assert result["claim_promotion"] is False


def test_changed_output_is_replay_mismatch():
    receipt, inputs, _ = _fixture()
    result = _replay(receipt, inputs, lambda item: {"energy": item["n"]})
    assert result["outcome"] == "REPLAY_MISMATCH"
    assert result["claim_promotion"] is False


def test_changed_input_fails_closed_before_runner():
    receipt, inputs, outputs = _fixture()
    called = []
    changed = copy.deepcopy(inputs)
    changed[1]["n"] = 999
    output_by_n = {16: outputs[0], 32: outputs[1], 64: outputs[2]}

    def runner(item):
        called.append(item["n"])
        return output_by_n[item["n"]]

    result = _replay(receipt, changed, runner)
    assert result["outcome"] == "INCONCLUSIVE"
    assert result["execution_results"][1]["error_type"] == "InputDigestMismatch"
    assert called == [16, 64]


def test_runner_exception_is_inconclusive():
    receipt, inputs, _ = _fixture()

    def runner(item):
        if item["n"] == 32:
            raise RuntimeError("replay failure")
        return {"energy": 1.2 if item["n"] == 16 else 1.05}

    result = _replay(receipt, inputs, runner)
    assert result["outcome"] == "INCONCLUSIVE"
    assert result["execution_results"][1]["error_type"] == "RuntimeError"


def test_non_json_runner_output_is_inconclusive():
    receipt, inputs, _ = _fixture()
    result = _replay(receipt, inputs, lambda item: float("nan"))
    assert result["outcome"] == "INCONCLUSIVE"
    assert result["execution_results"][0]["error_type"] == "ValueError"


def test_invalid_receipt_contract_is_inconclusive():
    receipt, inputs, outputs = _fixture()
    receipt["claim_promotion"] = True
    result = _replay(receipt, inputs, lambda item: outputs[inputs.index(item)])
    assert result["valid"] is False
    assert result["outcome"] == "INCONCLUSIVE"


def test_invalid_runner_digest_is_inconclusive():
    receipt, inputs, _ = _fixture()
    result = replay_refinement_evidence(
        receipt, input_snapshots=inputs, runner=lambda item: item,
        runner_id="runner", runner_source_sha256="bad", runtime_id="runtime",
    )
    assert result["outcome"] == "INCONCLUSIVE"


def test_input_mutation_by_runner_does_not_change_later_snapshots():
    receipt, inputs, _ = _fixture()

    def mutating_runner(item):
        item["n"] = -1
        return {"mutated": True}

    result = _replay(receipt, inputs, mutating_runner)
    assert result["outcome"] == "REPLAY_MISMATCH"
    assert inputs == [{"n": 16}, {"n": 32}, {"n": 64}]
