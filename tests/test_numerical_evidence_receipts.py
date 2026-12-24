import pytest

from imia.numerical_evidence_receipts import create_refinement_evidence
from imia.reference_verification import sha256_json


def _receipt():
    inputs = [{"n": 16}, {"n": 32}, {"n": 64}]
    outputs = [{"energy": 1.2}, {"energy": 1.1}, {"energy": 1.05}]
    return create_refinement_evidence(
        problem_id="navier-stokes",
        method_id="fourier-galerkin-euler-diagnostic",
        metric_name="energy",
        resolution_labels=["N16", "N32", "N64"],
        metric_values=[1.2, 1.1, 1.05],
        input_snapshots=inputs,
        output_snapshots=outputs,
    )


def test_receipt_binds_each_input_and_output_snapshot():
    receipt = _receipt()
    assert receipt["executions"][0]["inputs_sha256"] == sha256_json({"n": 16})
    assert receipt["executions"][2]["outputs_sha256"] == sha256_json({"energy": 1.05})
    assert len({row["outputs_sha256"] for row in receipt["executions"]}) == 3


def test_receipt_never_promotes_diagnostics_to_convergence_or_error_bound():
    receipt = _receipt()
    assert receipt["evidence_class"] == "FINITE_RESOLUTION_DIAGNOSTIC"
    assert receipt["convergence_claim"] is False
    assert receipt["error_bound"] is None
    assert receipt["claim_promotion"] is False
    assert receipt["diagnostics"]["status"] == "DIAGNOSTIC_ONLY"


@pytest.mark.parametrize("field,value", [
    ("problem_id", ""), ("method_id", " "), ("metric_name", ""),
])
def test_receipt_rejects_missing_identity_fields(field, value):
    args = dict(problem_id="p", method_id="m", metric_name="x",
                resolution_labels=["a", "b"], metric_values=[1, 2],
                input_snapshots=[{}, {}], output_snapshots=[{}, {}])
    args[field] = value
    with pytest.raises(ValueError):
        create_refinement_evidence(**args)


def test_receipt_rejects_misaligned_series():
    with pytest.raises(ValueError, match="equal lengths"):
        create_refinement_evidence(
            problem_id="p", method_id="m", metric_name="x",
            resolution_labels=["a", "b"], metric_values=[1, 2],
            input_snapshots=[{}], output_snapshots=[{}, {}],
        )


def test_receipt_rejects_duplicate_or_empty_resolution_labels():
    for labels in (["same", "same"], ["", "N2"]):
        with pytest.raises(ValueError):
            create_refinement_evidence(
                problem_id="p", method_id="m", metric_name="x",
                resolution_labels=labels, metric_values=[1, 2],
                input_snapshots=[{}, {}], output_snapshots=[{}, {}],
            )


def test_receipt_rejects_nonfinite_metrics():
    with pytest.raises(ValueError):
        create_refinement_evidence(
            problem_id="p", method_id="m", metric_name="x",
            resolution_labels=["a", "b"], metric_values=[1, float("nan")],
            input_snapshots=[{}, {}], output_snapshots=[{}, {}],
        )


def test_receipt_rejects_non_json_snapshots():
    with pytest.raises((TypeError, ValueError)):
        create_refinement_evidence(
            problem_id="p", method_id="m", metric_name="x",
            resolution_labels=["a", "b"], metric_values=[1, 2],
            input_snapshots=[{"n": 1}, {"bad": float("nan")}],
            output_snapshots=[{}, {}],
        )
