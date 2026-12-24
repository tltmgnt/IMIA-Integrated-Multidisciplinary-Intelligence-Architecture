import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from imia.independent_verifier_receipt import validate_signed_verifier_receipt
from imia.verifier_runner import (
    VerifierRunnerError, hash_source_tree, run_docker_verifier,
)


def test_hash_source_tree_is_stable_and_content_sensitive(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    (source / "b.py").write_text("print('b')", encoding="utf-8")
    (source / "a.py").write_text("print('a')", encoding="utf-8")
    first = hash_source_tree(source)
    assert first == hash_source_tree(source)
    (source / "a.py").write_text("print('changed')", encoding="utf-8")
    assert hash_source_tree(source) != first


def test_hash_source_tree_rejects_symlinks(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    target = tmp_path / "target"
    target.write_text("secret", encoding="utf-8")
    (source / "link").symlink_to(target)
    with pytest.raises(VerifierRunnerError, match="symlinks"):
        hash_source_tree(source)


def test_runner_pins_image_and_uses_constrained_docker(tmp_path, monkeypatch):
    source = tmp_path / "src"
    source.mkdir()
    (source / "candidate.py").write_text("print('ok')", encoding="utf-8")
    lock = tmp_path / "requirements.lock"
    lock.write_text("pytest==8.0.0", encoding="utf-8")
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    private = Ed25519PrivateKey.generate().private_bytes_raw()
    seen = {}

    def fake_run(command, **kwargs):
        seen["command"] = command
        seen["kwargs"] = kwargs
        return SimpleNamespace(returncode=0, stdout=b"ok\n", stderr=b"")

    monkeypatch.setattr("imia.verifier_runner.subprocess.run", fake_run)
    result = run_docker_verifier(
        source_dir=source, command=["python", "candidate.py"],
        image="registry.example/verifier@sha256:" + "a" * 64,
        run_id="run-1", theorem_digest="b" * 64, verifier_id="verifier-2",
        verifier_key_id="key-2", implementation_id="impl-2",
        environment_id="env-2", toolchain="python:3.11",
        dependency_lock=lock, method="interval proof",
        method_difference="symbolic proof", private_key_raw=private,
    )
    cmd = seen["command"]
    assert "--network=none" in cmd
    assert "--read-only" in cmd
    assert "--cap-drop=ALL" in cmd
    assert "--security-opt=no-new-privileges:true" in cmd
    assert "--pids-limit=128" in cmd
    assert result["runner_execution_observed"] is True
    assert result["independent_host_attested"] is False
    assert result["receipt"]["exit_code"] == 0
    assert result["receipt"]["outcome"] == "SUCCESS"
    assert result["stdout"] == "ok\n"


def test_runner_rejects_mutable_image_tag(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    lock = tmp_path / "requirements.lock"
    lock.write_text("x", encoding="utf-8")
    with pytest.raises(VerifierRunnerError, match="immutable sha256"):
        run_docker_verifier(
            source_dir=source, command=["python", "-V"], image="python:3.11",
            run_id="r", theorem_digest="b" * 64, verifier_id="v",
            verifier_key_id="k", implementation_id="i", environment_id="e",
            toolchain="python", dependency_lock=lock, method="a",
            method_difference="b", private_key_raw=b"x" * 32,
        )


def test_runner_rejects_nonzero_exit_but_preserves_signed_failure(tmp_path, monkeypatch):
    source = tmp_path / "src"
    source.mkdir()
    (source / "candidate.py").write_text("raise SystemExit(1)", encoding="utf-8")
    lock = tmp_path / "requirements.lock"
    lock.write_text("x", encoding="utf-8")
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    private = Ed25519PrivateKey.generate().private_bytes_raw()
    monkeypatch.setattr(
        "imia.verifier_runner.subprocess.run",
        lambda *a, **k: SimpleNamespace(returncode=1, stdout=b"", stderr=b"failed"),
    )
    result = run_docker_verifier(
        source_dir=source, command=["python", "candidate.py"],
        image="registry.example/verifier@sha256:" + "a" * 64,
        run_id="r", theorem_digest="b" * 64, verifier_id="v",
        verifier_key_id="k", implementation_id="i", environment_id="e",
        toolchain="python", dependency_lock=lock, method="a",
        method_difference="b", private_key_raw=private,
    )
    assert result["receipt"]["outcome"] == "FAILED"
    assert result["receipt"]["exit_code"] == 1


def test_runner_receipt_verifies_against_campaign_bindings(tmp_path, monkeypatch):
    source = tmp_path / "src"
    source.mkdir()
    (source / "candidate.py").write_text("print('ok')", encoding="utf-8")
    lock = tmp_path / "requirements.lock"
    lock.write_text("pytest==8.0.0", encoding="utf-8")
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    private = Ed25519PrivateKey.generate()
    raw_private = private.private_bytes_raw()
    public = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    monkeypatch.setattr(
        "imia.verifier_runner.subprocess.run",
        lambda *a, **k: SimpleNamespace(returncode=0, stdout=b"ok", stderr=b""),
    )
    result = run_docker_verifier(
        source_dir=source, command=["python", "candidate.py"],
        image="registry.example/verifier@sha256:" + "a" * 64,
        run_id="r", theorem_digest="b" * 64, verifier_id="verifier-B",
        verifier_key_id="key-B", implementation_id="impl-B", environment_id="env-B",
        toolchain="python:3.11", dependency_lock=lock, method="interval method",
        method_difference="symbolic method", private_key_raw=raw_private,
    )
    receipt = result["receipt"]
    validated = validate_signed_verifier_receipt(
        receipt,
        trusted_public_keys={"key-B": public},
        expected={
            "run_id": "r", "candidate_digest": hash_source_tree(source),
            "theorem_digest": "b" * 64, "output_digest": receipt["output_digest"],
        },
        producer={
            "operator_id": "operator-A", "implementation_id": "impl-A",
            "environment_id": "env-A",
        },
    )
    assert validated["status"] == "SIGNED_RECEIPT_VALID"
    assert validated["theorem_verified"] is False
