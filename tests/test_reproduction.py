import copy

import pytest

from imia.experiment import create_experiment_record
from imia.reproduction import (
    ExecutionProvenance,
    compare_independent_reproduction,
    create_execution_provenance,
    review_reproduction,
)


def sample_record():
    problem = {
        "problem_id": "reproduction-test",
        "title": "Small bounded optimization",
        "variables": {"x": {"min": 0, "max": 2}},
        "objective": {"sense": "max", "coefficients": {"x": 1}},
        "constraints": [],
    }
    return create_experiment_record(problem)


def provenance(record, **overrides):
    values = {
        "backend_id": "imia-bounded-engine",
        "backend_version": "1",
        "execution_instance_id": "worker-a",
        "platform": "linux-x86_64",
        "runtime": "python-3.11",
        "configuration": {"max_states": 100000},
        "environment": {"image": "container-a"},
        "execution_id": "run-a",
    }
    values.update(overrides)
    return create_execution_provenance(record, **values)


def test_distinct_environment_matching_result_is_independent_candidate():
    record = sample_record()
    first = provenance(record)
    second = provenance(
        record, execution_id="run-b", execution_instance_id="worker-b",
        environment={"image": "container-b"},
    )
    comparison = compare_independent_reproduction(first, second)
    assert comparison["status"] == "INDEPENDENT_MATCH"
    assert comparison["knowledge_promoted"] is False


def test_same_declared_environment_is_not_independent():
    record = sample_record()
    first = provenance(record)
    second = provenance(record, execution_id="run-b")
    assert compare_independent_reproduction(first, second)["status"] == "NOT_INDEPENDENT"


def test_distinct_environment_with_different_result_is_divergence():
    record = sample_record()
    first = provenance(record)
    altered = copy.deepcopy(record)
    altered["result_digest"] = "f" * 64
    second = provenance(
        altered, execution_id="run-b", execution_instance_id="worker-b",
        environment={"image": "container-b"},
    )
    assert compare_independent_reproduction(first, second)["status"] == "DIVERGENCE"


def test_different_problem_digest_is_incomparable():
    first_record = sample_record()
    second_record = copy.deepcopy(first_record)
    second_record["problem_digest"] = "a" * 64
    first = provenance(first_record)
    second = provenance(
        second_record, execution_id="run-b", execution_instance_id="worker-b",
        environment={"image": "container-b"},
    )
    assert compare_independent_reproduction(first, second)["status"] == "INCOMPARABLE"


def test_duplicate_execution_id_is_not_independent():
    record = sample_record()
    first = provenance(record)
    second = provenance(record, execution_instance_id="worker-b")
    assert compare_independent_reproduction(first, second)["status"] == "INSUFFICIENT_EVIDENCE"


def test_tampered_provenance_fails_closed():
    record = sample_record()
    first = provenance(record).to_dict()
    first["environment_digest"] = "0" * 64
    comparison = compare_independent_reproduction(first, provenance(record, execution_id="run-b"))
    assert comparison["status"] == "INSUFFICIENT_EVIDENCE"
    assert any("digest mismatch" in error for error in comparison["errors"])


def test_acceptance_requires_independent_matching_comparison():
    record = sample_record()
    first = provenance(record)
    same_env = provenance(record, execution_id="run-b")
    comparison = compare_independent_reproduction(first, same_env)
    with pytest.raises(ValueError, match="INDEPENDENT_MATCH"):
        review_reproduction(
            comparison, reviewer="reviewer", decision="ACCEPT_AS_COMPUTATIONAL_REPRODUCTION"
        )


def test_review_is_explicit_and_does_not_promote_knowledge():
    record = sample_record()
    first = provenance(record)
    second = provenance(
        record, execution_id="run-b", execution_instance_id="worker-b",
        environment={"image": "container-b"},
    )
    comparison = compare_independent_reproduction(first, second)
    review = review_reproduction(
        comparison, reviewer="reviewer",
        decision="ACCEPT_AS_COMPUTATIONAL_REPRODUCTION",
        note="Matching encoded output across declared environments.",
    )
    assert review["scope"] == "COMPUTATIONAL_REPRODUCIBILITY_ONLY"
    assert review["knowledge_promoted"] is False
    assert review["empirical_replication_established"] is False


def test_invalid_provenance_schema_is_insufficient_evidence():
    record = sample_record()
    first = provenance(record).to_dict()
    first["schema"] = "unknown"
    first["provenance_digest"] = "bad"
    second = provenance(record, execution_id="run-b")
    assert compare_independent_reproduction(first, second)["status"] == "INSUFFICIENT_EVIDENCE"


def test_different_process_id_alone_does_not_establish_independence():
    record = sample_record()
    first = provenance(record)
    second = provenance(record, execution_id="run-b", execution_instance_id="worker-b")
    assert compare_independent_reproduction(first, second)["status"] == "NOT_INDEPENDENT"
