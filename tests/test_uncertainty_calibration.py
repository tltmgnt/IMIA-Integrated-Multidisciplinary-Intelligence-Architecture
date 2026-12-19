import math

import pytest

from imia.calibration import CalibrationRecord
from imia.units import Quantity
from imia.uncertainty import (
    UncertaintyBudget,
    UncertaintyComponent,
    propagate_sum_difference,
    propagate_covariance,
)


def test_independent_uncertainty_budget_uses_root_sum_of_squares():
    budget = UncertaintyBudget(
        "length", "m",
        [UncertaintyComponent("instrument", 0.3), UncertaintyComponent("repeatability", 0.4)],
    )
    assert budget.standard_uncertainty() == pytest.approx(0.5)


def test_sensitivity_coefficients_are_applied():
    assert propagate_sum_difference([0.2, 0.1], [2.0, 3.0]) == pytest.approx(math.sqrt(0.25))


def test_difference_sensitivity_sign_does_not_reduce_independent_uncertainty():
    assert propagate_sum_difference([0.2, 0.1], [1.0, -1.0]) == pytest.approx(math.sqrt(0.05))


def test_uncertainty_rejects_negative_and_non_finite_values():
    with pytest.raises(ValueError):
        UncertaintyComponent("bad", -0.1).validate()
    with pytest.raises(ValueError):
        UncertaintyComponent("bad", float("nan")).validate()


def test_budget_rejects_duplicate_component_names():
    budget = UncertaintyBudget(
        "length", "m",
        [UncertaintyComponent("instrument", 0.1), UncertaintyComponent("instrument", 0.2)],
    )
    assert any("duplicate" in error for error in budget.validate())


def test_budget_requires_components():
    assert not UncertaintyBudget("x", "m").validate() == []


def calibration(**kwargs):
    values = dict(
        calibration_id="CAL-1",
        instrument_id="METER-1",
        calibrated_at="2026-01-01T00:00:00Z",
        valid_until="2027-01-01T00:00:00Z",
        reference_standard_id="STD-1",
        method="comparison against reference",
        standard_uncertainty=Quantity(0.01, "m"),
        evidence_refs=["E-1"],
    )
    values.update(kwargs)
    return CalibrationRecord(**values)


def test_valid_calibration_record():
    assert calibration().validate() == []


def test_calibration_rejects_expiry_before_calibration():
    record = calibration(valid_until="2025-01-01T00:00:00Z")
    assert any("later than" in error for error in record.validate())


def test_calibration_requires_timezone():
    record = calibration(calibrated_at="2026-01-01T00:00:00")
    assert any("timezone" in error for error in record.validate())


def test_calibration_rejects_negative_uncertainty():
    record = calibration(standard_uncertainty=Quantity(-0.01, "m"))
    assert any("non-negative" in error for error in record.validate())


def test_covariance_propagation_includes_correlation():
    result = propagate_covariance(
        [0.2, 0.1], [1.0, 1.0],
        [[0.04, 0.01], [0.01, 0.01]],
        linearity="locally_linear",
    )
    assert result["combined_standard_uncertainty"] == pytest.approx(math.sqrt(0.07))
    assert result["warning"] is None


def test_covariance_propagation_negative_correlation():
    result = propagate_covariance(
        [0.2, 0.1], [1.0, -1.0],
        [[0.04, 0.01], [0.01, 0.01]],
        linearity="locally_linear",
    )
    assert result["combined_standard_uncertainty"] == pytest.approx(math.sqrt(0.03))


@pytest.mark.parametrize("matrix", [
    [[0.04, 0.02], [0.01, 0.01]],  # asymmetric
    [[0.04, 0.03], [0.03, 0.01]],  # not positive semidefinite
    [[0.03, 0.0], [0.0, 0.01]],    # diagonal mismatch
])
def test_covariance_propagation_rejects_invalid_matrix(matrix):
    with pytest.raises(ValueError):
        propagate_covariance([0.2, 0.1], [1.0, 1.0], matrix)


def test_strongly_nonlinear_model_requires_explicit_first_order_override():
    args = ([0.2], [1.0], [[0.04]])
    with pytest.raises(ValueError, match="strongly nonlinear"):
        propagate_covariance(*args, linearity="strongly_nonlinear")
    result = propagate_covariance(
        *args, linearity="strongly_nonlinear", allow_first_order_approximation=True
    )
    assert result["warning"] is not None
