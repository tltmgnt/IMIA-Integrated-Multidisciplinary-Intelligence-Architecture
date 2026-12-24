from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from imia.domain_campaign_models import run_domain_campaign
from imia.reference_campaign_models import list_reference_campaigns, run_reference_campaign
from imia.reference_verification import compare_reference_implementations, create_frozen_case

FIXTURES = {
    "riemann-hypothesis": {"real_part": 0.5, "heights": [10.0, 20.0], "N": 4096},
    "navier-stokes": {"viscosity": 0.1, "dt": 0.001, "seed": 20261224},
    "yang-mills-mass-gap": {"side_length": 2, "rotation_angle": 0.2},
    "hodge-conjecture": {"target": ["2/3", "5/7"]},
    "birch-swinnerton-dyer": {"primes": [3, 5, 7, 11, 13, 17, 19]},
    "p-vs-np": {"variable_counts": [4, 6, 8, 10, 12]},
}


def _candidate(problem_id, _inputs):
    record = run_domain_campaign(problem_id)
    output = record["output"]
    if problem_id == "riemann-hypothesis":
        return {"samples": [
            {"t": row["t"], "magnitude_2N": round(row["magnitude_2N"], 9),
             "successive_difference": round(row["successive_difference"], 9)}
            for row in output
        ]}
    if problem_id == "navier-stokes":
        return {key: (round(value, 10) if isinstance(value, float) else value)
                for key, value in output.items()}
    if problem_id == "yang-mills-mass-gap":
        return {key: (round(value, 10) if isinstance(value, float) else value)
                for key, value in output.items()}
    if problem_id == "hodge-conjecture":
        return {key: output[key] for key in (
            "target_class", "algebraic_cycle_classes", "cycle_span_contains_target", "hodge_type")}
    if problem_id == "birch-swinnerton-dyer":
        return {"local_factors": output}
    if problem_id == "p-vs-np":
        return {"instances": output}
    raise AssertionError(problem_id)


def _reference(problem_id, inputs):
    result = run_reference_campaign(problem_id, inputs)
    return {key: value for key, value in result.items() if key != "method"}


@pytest.mark.parametrize("problem_id", list(FIXTURES))
def test_reference_path_matches_candidate_for_frozen_bounded_case(problem_id):
    inputs = FIXTURES[problem_id]
    frozen = create_frozen_case(
        case_id=f"m69-{problem_id}-fixture-v1",
        problem_id=problem_id,
        contract_version="imia.domain-model/1.0",
        inputs=inputs,
    )
    root = Path(__file__).resolve().parents[1]
    reference_source = root / "src" / "imia" / "reference_campaign_models.py"
    candidate_source = root / "src" / "imia" / "domain_campaign_models.py"
    reference_digest = hashlib.sha256(reference_source.read_bytes()).hexdigest()
    candidate_digest = hashlib.sha256(candidate_source.read_bytes()).hexdigest()
    result = compare_reference_implementations(
        frozen,
        candidate_runner=lambda values: _candidate(problem_id, values),
        reference_runner=lambda values: _reference(problem_id, values),
        candidate_implementation_id=f"imia-domain-model-{problem_id}-v1",
        reference_implementation_id=f"imia-reference-model-{problem_id}-v1",
        candidate_author_identity="candidate-author-unverified",
        reference_author_identity="reference-author-unverified",
        candidate_source_sha256=candidate_digest,
        reference_source_sha256=reference_digest,
    )
    assert result["valid"], result
    assert result["outcome"] == "MATCH", result
    assert result["inputs_sha256"] == frozen["inputs_sha256"]
    assert result["candidate_output_sha256"] == result["reference_output_sha256"]
    assert result["claim_promotion"] is False
    assert result["requires_external_independence_review"] is True


def test_reference_registry_covers_exactly_six_campaigns():
    assert set(list_reference_campaigns()) == set(FIXTURES)


def test_reference_implementation_module_does_not_import_candidate_module():
    source = (Path(__file__).resolve().parents[1] /
              "src" / "imia" / "reference_campaign_models.py").read_text()
    assert "domain_campaign_models" not in source
