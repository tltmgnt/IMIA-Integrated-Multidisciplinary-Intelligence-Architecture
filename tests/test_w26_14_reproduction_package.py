from __future__ import annotations

import copy

import pytest

from imia.w26_12_release_evaluation import evaluate_verified_benchmark_release
from imia.w26_14_reproduction_package import (
    ReproductionPackageError,
    create_reproduction_package,
    create_verified_reproduction_receipt,
    verify_evaluation_report,
    verify_reproduction_package,
)
from test_w26_12_release_evaluation import _release


def evaluated_release():
    manifest, contents = _release()
    report = evaluate_verified_benchmark_release(manifest=manifest, artifact_bytes=contents)
    return manifest, contents, report


def test_verifies_report_content_digest_and_release_bindings():
    manifest, contents, report = evaluated_release()
    checked = verify_evaluation_report(report=report, manifest=manifest, artifact_bytes=contents)
    assert checked["valid"] is True
    assert checked["evaluation_sha256"] == report["evaluation_sha256"]


def test_rejects_report_tampering_even_when_release_bytes_are_intact():
    manifest, contents, report = evaluated_release()
    changed = copy.deepcopy(report)
    changed["evaluation"]["held_out_case_count"] = 999
    checked = verify_evaluation_report(report=changed, manifest=manifest, artifact_bytes=contents)
    assert checked["valid"] is False
    assert "evaluation report digest mismatch" in checked["errors"]


def test_rejects_report_bound_to_different_artifact_role_digest():
    manifest, contents, report = evaluated_release()
    changed = copy.deepcopy(report)
    changed["artifact_role_digests"]["test_data"] = "0" * 64
    changed["evaluation_sha256"] = report["evaluation_sha256"]
    checked = verify_evaluation_report(report=changed, manifest=manifest, artifact_bytes=contents)
    assert checked["valid"] is False
    assert "evaluation report digest mismatch" in checked["errors"]


def test_package_binds_command_environment_and_report():
    manifest, contents, report = evaluated_release()
    package = create_reproduction_package(
        report=report, manifest=manifest, artifact_bytes=contents,
        command=["python", "-m", "imia.w26_12_cli"], working_directory=".",
        python_version="3.12.1", platform_description="linux-x86_64",
        implementation="CPython",
    )
    checked = verify_reproduction_package(
        package=package, report=report, manifest=manifest, artifact_bytes=contents
    )
    assert checked["valid"] is True
    assert package["execution_performed"] is False
    assert package["environment_lock_sha256"]


def test_package_tampering_is_rejected():
    manifest, contents, report = evaluated_release()
    package = create_reproduction_package(
        report=report, manifest=manifest, artifact_bytes=contents,
        command=["python", "-m", "imia.w26_12_cli"], working_directory=".",
    )
    changed = dict(package)
    changed["command"] = ["python", "-c", "pass"]
    checked = verify_reproduction_package(
        package=changed, report=report, manifest=manifest, artifact_bytes=contents
    )
    assert checked["valid"] is False
    assert "reproduction package digest mismatch" in checked["errors"]


def test_verified_receipt_requires_valid_report_and_package():
    manifest, contents, report = evaluated_release()
    package = create_reproduction_package(
        report=report, manifest=manifest, artifact_bytes=contents,
        command=["python", "-m", "imia.w26_12_cli"], working_directory=".",
    )
    receipt = create_verified_reproduction_receipt(
        package=package, report=report, manifest=manifest, artifact_bytes=contents,
        reproducer_id="external-lab", reproducer_affiliation="independent-lab",
        executed_utc="2026-12-25T13:00:00Z", outcome="exact_reproduction",
        reproduced_evaluation_sha256=report["evaluation_sha256"],
    )
    assert receipt["reproduction_package_sha256"] == package["package_sha256"]
    tampered = copy.deepcopy(report)
    tampered["candidate_id"] = "forged"
    with pytest.raises(ReproductionPackageError, match="evaluation report digest mismatch"):
        create_verified_reproduction_receipt(
            package=package, report=tampered, manifest=manifest, artifact_bytes=contents,
            reproducer_id="external-lab", reproducer_affiliation="independent-lab",
            executed_utc="2026-12-25T13:00:00Z", outcome="exact_reproduction",
            reproduced_evaluation_sha256=report["evaluation_sha256"],
        )
