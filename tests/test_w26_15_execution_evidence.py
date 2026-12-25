import copy

import pytest

from imia.w26_15_execution_evidence import (
    ExecutionEvidenceError,
    create_execution_evidence,
    verify_execution_evidence,
)


@pytest.fixture
def inputs():
    package = {
        "package_sha256": "a" * 64,
        "release_id": "release-1",
        "manifest_sha256": "b" * 64,
        "evaluation_sha256": "c" * 64,
        "environment_lock_sha256": "d" * 64,
        "command": ["python", "-m", "imia.evaluate"],
        "working_directory": "/workspace",
    }
    raw = {
        "stdout": b"evaluation complete\n",
        "stderr": b"",
        "output_artifacts": {"report.json": b'{"score":1}\n', "trace.bin": b"\x00\x01"},
    }
    metadata = {
        "exit_code": 0,
        "started_utc": "2026-12-25T10:00:00Z",
        "completed_utc": "2026-12-25T10:01:00Z",
        "reproducer_id": "reviewer-2",
        "reproducer_affiliation": "Independent Lab",
        "machine_description": "Linux x86_64, declared by runner",
        "reproduced_evaluation_sha256": "c" * 64,
    }
    return package, raw, metadata


def test_exact_reproduction_binds_package_and_all_raw_outputs(inputs):
    package, raw, metadata = inputs
    record = create_execution_evidence(package=package, **raw, **metadata)
    assert record["outcome"] == "exact_reproduction"
    assert record["execution_authenticated"] is False
    checked = verify_execution_evidence(
        record=record, package=package, **raw
    )
    assert checked["valid"] is True
    assert checked["evidence_sha256"] == record["evidence_sha256"]


def test_detects_stdout_stderr_and_output_tampering(inputs):
    package, raw, metadata = inputs
    record = create_execution_evidence(package=package, **raw, **metadata)
    changed = dict(raw)
    changed["stdout"] = b"altered\n"
    checked = verify_execution_evidence(record=record, package=package, **changed)
    assert checked["valid"] is False
    assert "stdout bytes do not match evidence record" in checked["errors"]

    changed = dict(raw)
    changed["output_artifacts"] = {"report.json": b"tampered"}
    checked = verify_execution_evidence(record=record, package=package, **changed)
    assert checked["valid"] is False
    assert "output artifact bytes do not match evidence record" in checked["errors"]


def test_preserves_failed_process_without_claiming_reproduction(inputs):
    package, raw, metadata = inputs
    failed = dict(metadata, exit_code=2, reproduced_evaluation_sha256=None)
    record = create_execution_evidence(package=package, **raw, **failed)
    assert record["outcome"] == "process_failed"
    assert record["exit_code"] == 2


def test_records_discrepancy_and_requires_summary(inputs):
    package, raw, metadata = inputs
    mismatch = dict(metadata, reproduced_evaluation_sha256="e" * 64)
    with pytest.raises(ExecutionEvidenceError, match="requires a discrepancy"):
        create_execution_evidence(package=package, **raw, **mismatch)
    mismatch["discrepancy_summary"] = "Held-out score differs."
    record = create_execution_evidence(package=package, **raw, **mismatch)
    assert record["outcome"] == "discrepancy"


def test_rejects_invalid_times_exit_codes_and_payload_types(inputs):
    package, raw, metadata = inputs
    with pytest.raises(ExecutionEvidenceError, match="precedes"):
        create_execution_evidence(
            package=package, **raw,
            **dict(metadata, started_utc="2026-12-25T10:02:00Z"),
        )
    with pytest.raises(ExecutionEvidenceError, match="integer"):
        create_execution_evidence(package=package, **raw, **dict(metadata, exit_code=True))
    with pytest.raises(ExecutionEvidenceError, match="must be bytes"):
        create_execution_evidence(
            package=package,
            **dict(raw, stdout="not bytes"),
            **metadata,
        )


def test_detects_record_mutation_and_package_mismatch(inputs):
    package, raw, metadata = inputs
    record = create_execution_evidence(package=package, **raw, **metadata)
    mutated = copy.deepcopy(record)
    mutated["machine_description"] = "different machine"
    checked = verify_execution_evidence(record=mutated, package=package, **raw)
    assert checked["valid"] is False
    assert "execution evidence digest mismatch" in checked["errors"]

    other_package = dict(package, package_sha256="f" * 64)
    checked = verify_execution_evidence(record=record, package=other_package, **raw)
    assert checked["valid"] is False
    assert "execution evidence is bound to a different package" in checked["errors"]
