"""Adversarial tests for the shared ALR assurance-record contract."""

import copy

import pytest

from imia.alr_assurance_contract import (
    ALRAssuranceContractError,
    CONTRACT_VERSION,
    canonical_bytes,
    canonical_digest,
    make_record,
    require_digest,
    require_nonempty,
    sha256_hex,
    verify_record,
)


def test_canonical_json_is_stable_and_utf8():
    assert canonical_bytes({"z": 1, "a": "μ"}) == '{"a":"μ","z":1}'.encode()
    assert canonical_digest({"a": 1, "b": 2}) == canonical_digest({"b": 2, "a": 1})


def test_non_finite_values_are_rejected():
    for value in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ALRAssuranceContractError):
            canonical_bytes({"bad": value})


def test_unsupported_json_values_are_rejected():
    for value in ({"bad": object()}, {"bad": {1, 2}}, {"bad": b"bytes"}):
        with pytest.raises(ALRAssuranceContractError):
            canonical_bytes(value)


def test_record_round_trip_and_tamper_detection():
    record = make_record(record_type="CHECKPOINT", payload={"digest": "a" * 64})
    assert verify_record(record)
    tampered = copy.deepcopy(record)
    tampered["payload"]["digest"] = "b" * 64
    with pytest.raises(ALRAssuranceContractError, match="digest mismatch"):
        verify_record(tampered)


def test_record_rejects_missing_and_extra_fields():
    record = make_record(record_type="CHECKPOINT", payload={})
    missing = dict(record)
    del missing["payload"]
    extra = {**record, "unexpected": True}
    for candidate in (missing, extra):
        with pytest.raises(ALRAssuranceContractError):
            verify_record(candidate)


def test_record_rejects_unknown_contract_version():
    record = make_record(record_type="CHECKPOINT", payload={})
    record["contract"] = "imia.alr-assurance-contract.v999"
    with pytest.raises(ALRAssuranceContractError):
        verify_record(record)


def test_previous_digest_is_validated_and_bound_into_record():
    previous = "c" * 64
    record = make_record(
        record_type="RECOVERY",
        payload={"attempt": 2},
        previous_digest=previous,
    )
    assert verify_record(record)
    assert record["previous_digest"] == previous
    with pytest.raises(ALRAssuranceContractError):
        make_record(record_type="RECOVERY", payload={}, previous_digest="bad")


def test_digest_shape_is_strict():
    for value in ("A" * 64, "a" * 63, "g" * 64, "", None):
        with pytest.raises(ALRAssuranceContractError):
            require_digest(value)


def test_nonempty_string_rejects_blank_and_non_string_values():
    for value in ("", "  ", None, 7):
        with pytest.raises(ALRAssuranceContractError):
            require_nonempty(value, "field")


def test_sha256_requires_bytes_and_matches_known_vector():
    assert sha256_hex(b"abc") == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )
    with pytest.raises(TypeError):
        sha256_hex("abc")


def test_record_digest_is_not_a_signature_or_trust_decision():
    record = make_record(record_type="CLAIM", payload={"claim_id": "C-1"})
    assert record["contract"] == CONTRACT_VERSION
    assert verify_record(record) is True
