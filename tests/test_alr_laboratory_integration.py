from datetime import datetime, timezone, timedelta
from hashlib import sha256

import pytest

from imia.alr_laboratory import (
    AuthorizationReceipt,
    AuthorizationReceiptVerifier,
    ExperimentScheduler,
    InterlockPolicy,
    InterlockReading,
    InstrumentAdapterRegistry,
    MeasurementProvenance,
    ScheduleRequest,
    SimulatedInstrumentAdapter,
    TwinSnapshot,
    TwinVariable,
    advance_digital_twin,
    build_measurement_provenance,
    evaluate_safety_interlocks,
)


NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


def twin():
    return TwinSnapshot(
        system_id="lab-1",
        revision=0,
        captured_at=NOW.isoformat(),
        model_id="thermal-linear-v1",
        variables={
            "temperature": TwinVariable(
                "temperature", 20.0, "degC", uncertainty=0.1,
                lower_bound=0.0, upper_bound=100.0,
                process_noise_per_sqrt_second=0.02,
            ),
            "pressure": TwinVariable(
                "pressure", 1.0, "kPa", uncertainty=0.01,
                lower_bound=0.0, upper_bound=10.0,
            ),
        },
        assumptions=("bounded test fixture",),
    )


def test_digital_twin_transition_is_versioned_and_propagates_uncertainty():
    result = advance_digital_twin(
        twin(),
        rates_per_second={"temperature": 0.5, "pressure": 0.0},
        elapsed_seconds=2.0,
        at=NOW + timedelta(seconds=2),
    )
    assert result.next_snapshot.revision == 1
    assert result.next_snapshot.variables["temperature"].value == 21.0
    assert result.next_snapshot.variables["temperature"].uncertainty > 0.1
    assert len(result.transition_digest) == 64
    assert "not a physical measurement" in " ".join(result.limitations)


def test_digital_twin_rejects_unknown_missing_and_nonfinite_rates():
    with pytest.raises(ValueError, match="rate keys mismatch"):
        advance_digital_twin(twin(), rates_per_second={"temperature": 1.0}, elapsed_seconds=1)
    with pytest.raises(ValueError, match="must be finite"):
        advance_digital_twin(
            twin(), rates_per_second={"temperature": float("nan"), "pressure": 0.0},
            elapsed_seconds=1,
        )


def test_digital_twin_rejects_transition_outside_declared_state_bounds():
    with pytest.raises(ValueError, match="violates state bounds"):
        advance_digital_twin(
            twin(), rates_per_second={"temperature": 100.0, "pressure": 0.0},
            elapsed_seconds=1,
        )


def test_simulated_instrument_adapter_is_explicitly_synthetic():
    registry = InstrumentAdapterRegistry()
    adapter = SimulatedInstrumentAdapter()
    registry.register(adapter)
    result = registry.acquire(adapter.adapter_id, twin(), ["temperature"])
    assert result["execution_mode"] == "simulation"
    assert result["synthetic"] is True
    assert result["measurements"][0]["status"] == "SYNTHETIC_TWIN_OUTPUT"


def test_simulated_adapter_stop_prevents_later_acquisition():
    registry = InstrumentAdapterRegistry()
    adapter = SimulatedInstrumentAdapter()
    registry.register(adapter)
    adapter.emergency_stop()
    with pytest.raises(RuntimeError, match="health check"):
        registry.acquire(adapter.adapter_id, twin(), ["temperature"])


def test_registry_rejects_duplicate_adapter_and_physical_dispatch():
    registry = InstrumentAdapterRegistry()
    registry.register(SimulatedInstrumentAdapter())
    with pytest.raises(ValueError, match="duplicate"):
        registry.register(SimulatedInstrumentAdapter())

    class PhysicalAdapter:
        adapter_id = "physical-1"
        adapter_version = "1.0"
        execution_mode = "physical"

        def health_check(self):
            return True

        def emergency_stop(self):
            pass

        def acquire(self, snapshot, measurement_names):
            raise AssertionError("physical dispatch must remain disabled")

    registry.register(PhysicalAdapter())
    with pytest.raises(PermissionError, match="physical adapter dispatch is disabled"):
        registry.acquire("physical-1", twin(), ["temperature"])


def test_scheduler_reserves_resources_without_executing_instruments():
    scheduler = ExperimentScheduler()
    reservation = scheduler.schedule(ScheduleRequest(
        "exp-a", ("spectrometer-1",), "2026-12-30T13:00:00Z",
        "2026-12-30T14:00:00Z", priority=2,
    ))
    assert reservation["status"] == "RESERVED"
    assert len(scheduler.reservations) == 1


def test_scheduler_rejects_overlapping_shared_instrument():
    scheduler = ExperimentScheduler()
    scheduler.schedule(ScheduleRequest(
        "exp-a", ("spectrometer-1",), "2026-12-30T13:00:00Z",
        "2026-12-30T14:00:00Z",
    ))
    with pytest.raises(RuntimeError, match="scheduling conflict"):
        scheduler.schedule(ScheduleRequest(
            "exp-b", ("spectrometer-1",), "2026-12-30T13:30:00Z",
            "2026-12-30T15:00:00Z",
        ))


def test_scheduler_allows_nonoverlap_and_different_resources():
    scheduler = ExperimentScheduler()
    scheduler.schedule(ScheduleRequest(
        "exp-a", ("spectrometer-1",), "2026-12-30T13:00:00Z",
        "2026-12-30T14:00:00Z",
    ))
    scheduler.schedule(ScheduleRequest(
        "exp-b", ("spectrometer-1",), "2026-12-30T14:00:00Z",
        "2026-12-30T15:00:00Z",
    ))
    scheduler.schedule(ScheduleRequest(
        "exp-c", ("microscope-1",), "2026-12-30T13:30:00Z",
        "2026-12-30T14:30:00Z",
    ))
    assert len(scheduler.reservations) == 3


def test_scheduler_cancel_is_only_allowed_before_start():
    scheduler = ExperimentScheduler()
    scheduler.schedule(ScheduleRequest(
        "exp-a", ("spectrometer-1",), "2026-12-30T13:00:00Z",
        "2026-12-30T14:00:00Z",
    ))
    cancelled = scheduler.cancel("exp-a", at=NOW)
    assert cancelled["status"] == "CANCELLED"
    with pytest.raises(ValueError, match="only RESERVED"):
        scheduler.cancel("exp-a", at=NOW)


def test_safety_interlocks_fail_closed_on_missing_stale_and_out_of_range():
    result = evaluate_safety_interlocks(
        [
            InterlockReading("door", "door_state", 1.0, "bool", NOW.isoformat(), "tripped"),
            InterlockReading(
                "temperature", "temperature", 120.0, "degC",
                (NOW - timedelta(minutes=5)).isoformat(),
            ),
        ],
        InterlockPolicy(
            max_age_seconds=10,
            limits={"temperature": (0.0, 80.0)},
            required_interlocks=("door", "temperature", "pressure"),
        ),
        now=NOW,
    )
    assert result["status"] == "STOP_REQUIRED"
    assert "MISSING_REQUIRED_INTERLOCK:pressure" in result["faults"]
    assert "INTERLOCK_NOT_CLEAR:door" in result["faults"]
    assert "STALE_OR_FUTURE_READING:temperature" in result["faults"]
    assert "ABOVE_LIMIT:temperature" in result["faults"]
    assert result["automatic_actuation"] is False


def test_safety_interlocks_clear_only_with_complete_fresh_readings():
    result = evaluate_safety_interlocks(
        [
            InterlockReading("door", "door_state", 0.0, "bool", NOW.isoformat()),
            InterlockReading("temperature", "temperature", 25.0, "degC", NOW.isoformat()),
        ],
        InterlockPolicy(
            max_age_seconds=10,
            limits={"temperature": (0.0, 80.0)},
            required_interlocks=("door", "temperature"),
        ),
        now=NOW,
    )
    assert result["status"] == "INTERLOCKS_CLEAR"
    assert result["hardware_interlock_enforced"] is False


def receipt(**changes):
    values = dict(
        authorization_id="auth-1",
        approver_id="reviewer-1",
        experiment_id="exp-1",
        plan_digest="a" * 64,
        scope="physical_lab_execution",
        issued_at=(NOW - timedelta(minutes=1)).isoformat(),
        expires_at=(NOW + timedelta(minutes=5)).isoformat(),
        nonce="nonce-1",
        key_id="lab-approver-key-1",
        signature="signed-payload",
    )
    values.update(changes)
    return AuthorizationReceipt(**values)


def test_human_authorization_requires_trusted_signature_and_is_one_time():
    verifier = AuthorizationReceiptVerifier(
        verify_signature=lambda key_id, payload, signature: (
            key_id == "lab-approver-key-1" and payload and signature == "signed-payload"
        )
    )
    accepted = verifier.verify_and_consume(
        receipt(), experiment_id="exp-1", plan_digest="a" * 64, now=NOW
    )
    assert accepted["authorized"] is True
    assert accepted["consumed"] is True
    replay = verifier.verify_and_consume(
        receipt(), experiment_id="exp-1", plan_digest="a" * 64, now=NOW
    )
    assert replay["authorized"] is False
    assert "authorization receipt has already been consumed" in replay["errors"]


def test_human_authorization_rejects_wrong_experiment_scope_expiry_and_signature():
    verifier = AuthorizationReceiptVerifier(verify_signature=lambda *_: False)
    result = verifier.verify_and_consume(
        receipt(scope="general", experiment_id="other"),
        experiment_id="exp-1", plan_digest="b" * 64,
        now=NOW + timedelta(hours=1),
    )
    assert result["authorized"] is False
    assert any("does not match" in error for error in result["errors"])
    assert any("scope" in error for error in result["errors"])
    assert any("expired" in error for error in result["errors"])
    assert not verifier.consumed_ids


def test_measurement_provenance_binds_raw_bytes_calibration_and_custody():
    raw = b"instrument raw payload\x00\x01"
    record = build_measurement_provenance(
        raw_payload=raw,
        measurement_id="m-1",
        experiment_id="exp-1",
        sample_id="sample-1",
        instrument_id="spectrometer-1",
        instrument_serial="SN-001",
        instrument_firmware="fw-2.1",
        calibration_id="cal-1",
        calibration_digest="b" * 64,
        method_id="method-uv-vis-v1",
        captured_at=NOW.isoformat(),
        name="absorbance",
        value=0.75,
        unit="AU",
        standard_uncertainty=0.01,
        source_record_id="raw-blob-1",
    )
    assert record.raw_payload_digest == sha256(raw).hexdigest()
    assert len(record.provenance_digest) == 64
    assert record.validate() == []


def test_measurement_provenance_rejects_missing_or_invalid_metrology_links():
    with pytest.raises(ValueError, match="calibration_digest"):
        build_measurement_provenance(
            raw_payload=b"raw",
            measurement_id="m-1",
            experiment_id="exp-1",
            sample_id="sample-1",
            instrument_id="spectrometer-1",
            instrument_serial="SN-001",
            instrument_firmware="fw-2.1",
            calibration_id="cal-1",
            calibration_digest="not-a-digest",
            method_id="method-1",
            captured_at=NOW.isoformat(),
            name="absorbance",
            value=0.75,
            unit="AU",
            standard_uncertainty=-0.01,
            source_record_id="raw-1",
        )


def test_measurement_provenance_chain_links_previous_record():
    previous = "c" * 64
    record = MeasurementProvenance(
        measurement_id="m-2", experiment_id="exp-1", sample_id="sample-1",
        instrument_id="i-1", instrument_serial="SN-1", instrument_firmware="fw-1",
        calibration_id="cal-1", calibration_digest="b" * 64, method_id="m-1",
        captured_at=NOW.isoformat(), name="temperature", value=25.0,
        unit="degC", standard_uncertainty=0.1, raw_payload_digest="a" * 64,
        source_record_id="raw-2", previous_measurement_digest=previous,
    )
    assert record.validate() == []
    assert len(record.provenance_digest) == 64
