import pytest

from imia.point_cloud_uncertainty import SCHEMA, PointCloudUncertainty


def _record(**updates):
    record = {
        "schema": SCHEMA,
        "point_count": 2,
        "coordinate_dimension": 2,
        "coordinate_unit": "mm",
        "coordinate_error_bounds": [[0.1, 0.2], [0.1, 0.2]],
        "sampling_design": "probability",
        "sampling_scheme": "simple_random_with_replacement",
        "missingness": "none",
        "dependence": "independent",
        "noise_model": "bounded",
        "calibration_status": "traceable",
        "calibration_ref": "calibration:2026-01",
        "provenance_refs": ["dataset:sample-1"],
    }
    record.update(updates)
    return record


def test_uncertainty_contract_round_trips_and_is_characterized():
    contract = PointCloudUncertainty.from_dict(_record())
    assert contract.uncertainty_status == "characterized"
    assert contract.validate_for_points([(0, 1), (2, 3)]) == []
    serialized = contract.to_dict()
    assert serialized["coordinate_error_bounds"] == [[0.1, 0.2], [0.1, 0.2]]
    assert serialized["uncertainty_status"] == "characterized"
    assert PointCloudUncertainty.from_dict(serialized) == contract


def test_unknown_uncertainty_is_explicit_not_zero():
    contract = PointCloudUncertainty.from_dict(_record(
        coordinate_error_bounds=None,
        sampling_design="unknown",
        sampling_scheme="unknown",
        missingness="unknown",
        dependence="unknown",
        noise_model="unknown",
        calibration_status="unknown",
        calibration_ref=None,
        provenance_refs=[],
    ))
    assert contract.uncertainty_status == "unknown"
    assert contract.coordinate_error_bounds is None
    assert contract.to_dict()["coordinate_error_bounds"] is None


def test_partial_uncertainty_is_not_misreported_as_complete():
    contract = PointCloudUncertainty.from_dict(_record(noise_model="unknown"))
    assert contract.uncertainty_status == "partial"


@pytest.mark.parametrize("updates", [
    {"coordinate_error_bounds": [[0.1, 0.2]]},
    {"coordinate_error_bounds": [[0.1], [0.2]]},
    {"coordinate_error_bounds": [[-0.1, 0.2], [0.1, 0.2]]},
    {"coordinate_error_bounds": [[float("nan"), 0.2], [0.1, 0.2]]},
    {"calibration_status": "traceable", "calibration_ref": None},
    {"missingness": "known", "missingness_description": None},
    {"dependence": "spatial", "dependence_description": None},
    {"sampling_design": "guess"},
])
def test_contract_rejects_ambiguous_or_invalid_declarations(updates):
    with pytest.raises(ValueError):
        PointCloudUncertainty.from_dict(_record(**updates))


def test_contract_rejects_unknown_fields_and_duplicate_provenance():
    with pytest.raises(ValueError, match="unknown uncertainty fields"):
        PointCloudUncertainty.from_dict(_record(units="cm"))
    with pytest.raises(ValueError, match="unique"):
        PointCloudUncertainty.from_dict(_record(provenance_refs=["same", "same"]))


def test_contract_checks_cloud_shape_without_coercing_or_estimating_uncertainty():
    contract = PointCloudUncertainty.from_dict(_record())
    assert contract.validate_for_points([(0, 1)]) == [
        "point_count does not match supplied point cloud"
    ]
    assert contract.validate_for_points([(0, 1, 2), (2, 3, 4)]) == [
        "coordinate_dimension does not match supplied point cloud"
    ]


def test_sampling_scheme_is_round_tripped_and_required_for_characterized_contract():
    contract = PointCloudUncertainty.from_dict(_record())
    assert contract.sampling_scheme == "simple_random_with_replacement"
    assert contract.to_dict()["sampling_scheme"] == "simple_random_with_replacement"
    assert PointCloudUncertainty.from_dict(contract.to_dict()) == contract


def test_unknown_sampling_scheme_keeps_contract_partial():
    contract = PointCloudUncertainty.from_dict(_record(sampling_scheme="unknown"))
    assert contract.uncertainty_status == "partial"


def test_invalid_sampling_scheme_is_rejected():
    with pytest.raises(ValueError, match="sampling_scheme"):
        PointCloudUncertainty.from_dict(_record(sampling_scheme="convenience_iid"))
