from __future__ import annotations

import sys

import pytest

from imia.w26_17_environment_snapshot import (
    EnvironmentSnapshotError,
    capture_environment_snapshot,
    verify_environment_snapshot,
)


def test_capture_and_verify_current_runtime_and_lock_bytes() -> None:
    locks = {"requirements.lock": b"package==1.2.3\n"}
    snapshot = capture_environment_snapshot(
        executable_path=sys.executable,
        lock_artifacts=locks,
        declared_platform={"runner": "isolated-ci"},
    )
    result = verify_environment_snapshot(
        snapshot=snapshot,
        executable_path=sys.executable,
        lock_artifacts=locks,
        declared_platform={"runner": "isolated-ci"},
    )
    assert result["valid"] is True
    assert snapshot["runtime"]["executable_sha256"]
    assert snapshot["lock_artifacts"]["requirements.lock"]["byte_count"] == len(
        locks["requirements.lock"]
    )
    assert snapshot["environment_authenticated"] is False
    assert snapshot["dependency_installation_verified"] is False


def test_lock_byte_change_invalidates_snapshot() -> None:
    snapshot = capture_environment_snapshot(
        executable_path=sys.executable,
        lock_artifacts={"requirements.lock": b"package==1.2.3\n"},
    )
    result = verify_environment_snapshot(
        snapshot=snapshot,
        executable_path=sys.executable,
        lock_artifacts={"requirements.lock": b"package==1.2.4\n"},
    )
    assert result["valid"] is False
    assert "current environment does not match captured snapshot" in result["errors"]


def test_snapshot_tampering_is_detected() -> None:
    snapshot = capture_environment_snapshot(
        executable_path=sys.executable,
        lock_artifacts={"lock.txt": b"exact bytes"},
    )
    snapshot["runtime"]["machine"] = "tampered"
    result = verify_environment_snapshot(
        snapshot=snapshot,
        executable_path=sys.executable,
        lock_artifacts={"lock.txt": b"exact bytes"},
    )
    assert result["valid"] is False
    assert "environment snapshot digest mismatch" in result["errors"]


@pytest.mark.parametrize(
    ("executable_path", "locks"),
    [
        ("relative/python", {"lock.txt": b"x"}),
        (sys.executable, {}),
        (sys.executable, {"lock.txt": "not bytes"}),
    ],
)
def test_invalid_capture_inputs_fail_closed(executable_path: str, locks: dict) -> None:
    with pytest.raises(EnvironmentSnapshotError):
        capture_environment_snapshot(executable_path=executable_path, lock_artifacts=locks)


def test_declared_platform_is_validated() -> None:
    with pytest.raises(EnvironmentSnapshotError, match="declared_platform"):
        capture_environment_snapshot(
            executable_path=sys.executable,
            lock_artifacts={"lock.txt": b"x"},
            declared_platform={"runner": 7},  # type: ignore[dict-item]
        )
