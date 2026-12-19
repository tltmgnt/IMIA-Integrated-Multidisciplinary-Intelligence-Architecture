from imia.evidence import EvidenceRecord
from imia.observations import ObservationRecord
from imia.traceability import validate_traceability
from imia.units import Quantity
from imia.verification import ClaimRecord


def evidence(eid="E-1"):
    return EvidenceRecord(
        evidence_id=eid,
        source_id="dataset:demo",
        locator="record/1",
        evidence_type="measurement",
        collected_at="2026-12-18T10:00:00Z",
        method="calibrated instrument",
    )


def observation(refs=None, **kwargs):
    values = dict(
        observation_id="O-1",
        subject_id="sample-1",
        property_name="length",
        value=Quantity(2.0, "m"),
        observed_at="2026-12-18T10:00:00Z",
        method="caliper",
        evidence_refs=refs or ["E-1"],
    )
    values.update(kwargs)
    return ObservationRecord(**values)


def test_valid_evidence_observation_and_claim_chain():
    claim = ClaimRecord("C-1", "Sample length is two metres")
    claim.transition("supported", evidence_refs=["E-1"], reviewer="reviewer-1")
    result = validate_traceability(
        [evidence()], [observation()], [claim], known_subject_ids={"sample-1"}
    )
    assert result.valid
    assert result.links_checked == 2


def test_missing_observation_evidence_reference_fails():
    result = validate_traceability([evidence()], [observation(["E-missing"])])
    assert not result.valid
    assert "missing evidence reference E-missing" in " ".join(result.errors)


def test_missing_claim_evidence_reference_fails():
    claim = ClaimRecord("C-2", "Claim", status="supported", evidence_refs=["E-404"])
    result = validate_traceability([evidence()], claims=[claim])
    assert not result.valid


def test_unknown_subject_fails_when_catalog_supplied():
    result = validate_traceability(
        [evidence()], [observation()], known_subject_ids={"other-sample"}
    )
    assert not result.valid
    assert any("unknown subject_id" in error for error in result.errors)


def test_negative_uncertainty_is_rejected():
    record = observation(standard_uncertainty=-0.1, uncertainty_unit="m")
    result = validate_traceability([evidence()], [record])
    assert not result.valid
    assert any("non-negative" in error for error in result.errors)


def test_incompatible_uncertainty_unit_is_rejected():
    record = observation(standard_uncertainty=0.1, uncertainty_unit="s")
    result = validate_traceability([evidence()], [record])
    assert not result.valid
    assert any("incompatible dimensions" in error for error in result.errors)


def test_duplicate_evidence_ids_are_rejected():
    result = validate_traceability([evidence(), evidence()])
    assert not result.valid
    assert any("duplicate evidence_id" in error for error in result.errors)


def test_observation_requires_timezone():
    record = observation(observed_at="2026-12-18T10:00:00")
    result = validate_traceability([evidence()], [record])
    assert not result.valid
    assert any("must include a timezone" in error for error in result.errors)

def test_calibration_evidence_reference_is_checked():
    from imia.calibration import CalibrationRecord

    calibration = CalibrationRecord(
        calibration_id="CAL-2",
        instrument_id="METER-2",
        calibrated_at="2026-01-01T00:00:00Z",
        valid_until="2027-01-01T00:00:00Z",
        reference_standard_id="STD-2",
        method="comparison",
        standard_uncertainty=Quantity(0.01, "m"),
        evidence_refs=["E-missing"],
    )
    result = validate_traceability([evidence()], calibration_records=[calibration])
    assert not result.valid
    assert any("CAL-2" in error and "E-missing" in error for error in result.errors)


def test_observation_links_to_calibration_valid_at_observation_time():
    from imia.calibration import CalibrationRecord

    calibration = CalibrationRecord(
        calibration_id="CAL-1",
        instrument_id="METER-1",
        calibrated_at="2026-01-01T00:00:00Z",
        valid_until="2027-01-01T00:00:00Z",
        reference_standard_id="STD-1",
        method="comparison",
        standard_uncertainty=Quantity(0.01, "m"),
        evidence_refs=["E-1"],
    )
    record = observation(
        observed_at="2026-06-01T00:00:00Z",
        calibration_id="CAL-1",
    )
    result = validate_traceability(
        [evidence()], [record], calibration_records=[calibration]
    )
    assert result.valid


def test_observation_rejects_missing_calibration_link():
    record = observation(calibration_id="CAL-MISSING")
    result = validate_traceability([evidence()], [record])
    assert not result.valid
    assert any("missing calibration CAL-MISSING" in error for error in result.errors)


def test_observation_rejects_calibration_outside_validity_interval():
    from imia.calibration import CalibrationRecord

    calibration = CalibrationRecord(
        calibration_id="CAL-OLD",
        instrument_id="METER-1",
        calibrated_at="2025-01-01T00:00:00Z",
        valid_until="2025-12-31T00:00:00Z",
        reference_standard_id="STD-1",
        method="comparison",
        standard_uncertainty=Quantity(0.01, "m"),
        evidence_refs=["E-1"],
    )
    record = observation(
        observed_at="2026-06-01T00:00:00Z",
        calibration_id="CAL-OLD",
    )
    result = validate_traceability(
        [evidence()], [record], calibration_records=[calibration]
    )
    assert not result.valid
    assert any("not valid at observation time" in error for error in result.errors)


def test_observation_validates_attached_uncertainty_budget_unit():
    from imia.uncertainty import UncertaintyBudget, UncertaintyComponent

    record = observation(
        uncertainty_budget=UncertaintyBudget(
            "length", "m", [UncertaintyComponent("instrument", 0.01)]
        )
    )
    assert record.validate() == []


def test_observation_rejects_incompatible_uncertainty_budget_unit():
    from imia.uncertainty import UncertaintyBudget, UncertaintyComponent

    record = observation(
        uncertainty_budget=UncertaintyBudget(
            "duration", "s", [UncertaintyComponent("clock", 0.01)]
        )
    )
    assert any("incompatible dimensions" in error for error in record.validate())
