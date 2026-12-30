from copy import deepcopy

import pytest

from imia.alr_assurance_contract import canonical_digest
from imia.alr_independent_reproduction import (
    ALRReproductionError,
    assess_independent_reproduction,
)


def _run(run_id, operator, implementation, env, output="e" * 64):
    return {
        "run_id": run_id,
        "operator_id": operator,
        "implementation_id": implementation,
        "environment_digest": env * 64,
        "source_commit": "a" * 40,
        "input_digest": "b" * 64,
        "output_digest": output,
        "command_digest": "c" * 64,
        "toolchain_digest": "d" * 64,
        "raw_output_locator": f"artifact://{run_id}/output.json",
        "completed": True,
    }


def _assess(primary=None, independent=None, **overrides):
    args = {
        "primary_run": primary or _run("r1", "op1", "impl1", "1"),
        "independent_run": independent or _run("r2", "op2", "impl2", "2"),
        "required_input_digest": "b" * 64,
        "required_source_commit": "a" * 40,
    }
    args.update(overrides)
    return assess_independent_reproduction(**args)


def test_matching_manifests_are_recorded_unverified_not_reproduced():
    result = _assess(
        independent=_run("r2", "op2", "impl2", "2", output="e" * 64)
    )
    assert result["status"] == "RECORDED_UNVERIFIED"
    assert result["output_match"] is True
    assert result["scientific_truth_established"] is False
    assert result["raw_artifacts_retrieved_and_rehashed"] is False
    assert result["campaign_registry_validated"] is False
    assert result["claim_state_transition"] == "NONE"
    assert result["evidence_promotion"] == "NOT_AUTHORIZED"
    assert result["tect_x_governance"] == "REVIEW_REQUIRED"
    assert result["independence"]["identity_authenticated"] is False
    assert result["independence"]["environment_attested"] is False


def test_declared_output_digest_mismatch_is_preserved_as_negative_result():
    result = _assess(
        independent=_run("r2", "op2", "impl2", "2", output="f" * 64)
    )
    assert result["status"] == "NOT_REPRODUCED"
    assert result["reason"] == "DECLARED_OUTPUT_DIGEST_MISMATCH"
    assert result["output_match"] is False
    assert result["evidence_promotion"] == "NOT_AUTHORIZED"


@pytest.mark.parametrize(
    ("primary", "independent", "message"),
    [
        (_run("r1", "op1", "impl1", "1"), _run("r1", "op2", "impl2", "2"),
         "distinct run IDs"),
        (_run("r1", "op1", "impl1", "1"), _run("r2", "op1", "impl2", "2"),
         "distinct operator"),
        (_run("r1", "op1", "impl1", "1"), _run("r2", "op2", "impl1", "2"),
         "distinct implementation"),
        (_run("r1", "op1", "impl1", "1"), _run("r2", "op2", "impl2", "1"),
         "distinct environment"),
    ],
)
def test_non_independent_run_pairs_are_rejected(primary, independent, message):
    with pytest.raises(ALRReproductionError, match=message):
        _assess(primary, independent)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("input_digest", "9" * 64, "input digest differs"),
        ("source_commit", "9" * 40, "source commit differs"),
        ("command_digest", "9" * 64, "command digests differ"),
        ("toolchain_digest", "9" * 64, "toolchain digests differ"),
    ],
)
def test_run_identity_and_method_mismatches_are_rejected(field, value, message):
    independent = _run("r2", "op2", "impl2", "2")
    independent[field] = value
    with pytest.raises(ALRReproductionError, match=message):
        _assess(independent=independent)


def test_both_runs_must_bind_exact_required_input_and_source():
    primary = _run("r1", "op1", "impl1", "1")
    independent = _run("r2", "op2", "impl2", "2")
    independent["input_digest"] = "9" * 64
    with pytest.raises(ALRReproductionError, match="input digest differs"):
        _assess(primary, independent)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("completed", False),
        ("completed", 1),
        ("output_digest", "not-a-digest"),
        ("environment_digest", "A" * 64),
        ("source_commit", "short"),
        ("raw_output_locator", " "),
    ],
)
def test_incomplete_or_malformed_run_is_rejected(field, value):
    primary = _run("r1", "op1", "impl1", "1")
    primary[field] = value
    with pytest.raises(ALRReproductionError):
        _assess(primary=primary)


def test_missing_and_unexpected_fields_are_rejected():
    primary = _run("r1", "op1", "impl1", "1")
    del primary["toolchain_digest"]
    primary["unreviewed_claim"] = True
    with pytest.raises(ALRReproductionError, match="fields are invalid"):
        _assess(primary=primary)


def test_non_string_manifest_keys_are_rejected_without_crashing():
    primary = _run("r1", "op1", "impl1", "1")
    primary[7] = "unexpected"
    with pytest.raises(ALRReproductionError, match="fields are invalid"):
        _assess(primary=primary)


def test_non_mapping_inputs_are_rejected():
    with pytest.raises(ALRReproductionError, match="must be a mapping"):
        _assess(primary=["not", "a", "manifest"])


def test_invalid_required_input_and_commit_are_rejected():
    with pytest.raises(ALRReproductionError, match="required_input_digest"):
        _assess(required_input_digest="invalid")
    with pytest.raises(ALRReproductionError, match="required_source_commit"):
        _assess(required_source_commit="not-a-commit")


def test_assessment_is_deterministic_and_digest_tampering_is_detectable():
    result = _assess()
    assert result == _assess()
    body = {key: value for key, value in result.items() if key != "reproduction_digest"}
    assert result["reproduction_digest"] == canonical_digest(body)
    body["status"] = "REPRODUCED"
    assert result["reproduction_digest"] != canonical_digest(body)


def test_assessment_does_not_mutate_supplied_manifests():
    primary = _run("r1", "op1", "impl1", "1")
    independent = _run("r2", "op2", "impl2", "2")
    before = deepcopy((primary, independent))
    _assess(primary, independent)
    assert (primary, independent) == before
