import pytest
from imia.alr_assurance_contract import (
    ALRAssuranceContractError, canonical_bytes, canonical_digest,
    make_record, require_digest, verify_record,
)

def test_canonical_json_is_stable_and_utf8():
    assert canonical_bytes({"z": 1, "a": "μ"}) == '{"a":"μ","z":1}'.encode()
    assert canonical_digest({"a": 1, "b": 2}) == canonical_digest({"b": 2, "a": 1})

def test_non_finite_values_rejected():
    with pytest.raises(ALRAssuranceContractError):
        canonical_bytes({"bad": float("nan")})

def test_record_round_trip_and_tamper_detection():
    record = make_record(record_type="CHECKPOINT", payload={"digest": "a"*64})
    assert verify_record(record)
    record["payload"]["digest"] = "b"*64
    with pytest.raises(ALRAssuranceContractError):
        verify_record(record)

def test_digest_shape_is_strict():
    with pytest.raises(ALRAssuranceContractError):
        require_digest("A"*64)
