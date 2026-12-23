import base64
import importlib.util
import json
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "tic_dataset_split.py"
SPEC = importlib.util.spec_from_file_location("tic_dataset_split_custody", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
SplitValidationError = MODULE.SplitValidationError
validate_signed_source_custody = MODULE.validate_signed_source_custody


def _canonical(document):
    payload = {key: value for key, value in document.items() if key != "signature"}
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def _fixture(tmp_path):
    private = Ed25519PrivateKey.generate()
    public_path = tmp_path / "trusted.pub"
    public_path.write_bytes(private.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    ))
    split = {
        "split_id": "split-v1",
        "source_batches": {"batch-train": "train", "batch-val": "validation", "batch-test": "test"},
    }
    manifests = tmp_path / "manifests"
    annotations = tmp_path / "annotations"
    manifests.mkdir()
    annotations.mkdir()
    records = []
    for batch_id, role in split["source_batches"].items():
        manifest = {"batch_id": batch_id, "dataset_role": role, "protocol_version": "tic-annotation-pilot-v1"}
        manifest_raw = json.dumps(manifest, sort_keys=True).encode()
        annotation_raw = (batch_id + "-ratings\n").encode()
        (manifests / f"{batch_id}.json").write_bytes(manifest_raw)
        (annotations / f"{batch_id}.jsonl").write_bytes(annotation_raw)
        import hashlib
        records.append({
            "batch_id": batch_id, "dataset_role": role,
            "manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
            "annotations_sha256": hashlib.sha256(annotation_raw).hexdigest(),
        })
    register = {
        "register_id": "register-v1", "created_utc": "2026-12-23T12:00:00Z",
        "protocol_version": "tic-source-batch-register-v1", "signer_id": "custodian-01",
        "batches": records,
    }
    register["signature"] = base64.b64encode(private.sign(_canonical(register))).decode()
    register_path = tmp_path / "register.json"
    register_path.write_text(json.dumps(register), encoding="utf-8")
    return split, register_path, public_path, manifests, annotations


def test_signed_source_register_reconciles_original_manifests_and_files(tmp_path):
    split, register, public, manifests, annotations = _fixture(tmp_path)
    result = validate_signed_source_custody(split, register, public, manifests, annotations)
    assert result["status"] == "verified"
    assert result["batch_count"] == 3
    assert result["signer_id"] == "custodian-01"


def test_rejects_untrusted_or_tampered_register_signature(tmp_path):
    split, register, public, manifests, annotations = _fixture(tmp_path)
    doc = json.loads(register.read_text())
    doc["signer_id"] = "forged"
    register.write_text(json.dumps(doc))
    with pytest.raises(SplitValidationError, match="signature verification failed"):
        validate_signed_source_custody(split, register, public, manifests, annotations)


def test_rejects_source_batch_role_mismatch_even_when_register_is_signed(tmp_path):
    split, register, public, manifests, annotations = _fixture(tmp_path)
    doc = json.loads(register.read_text())
    doc["batches"][0]["dataset_role"] = "test"
    doc.pop("signature")
    private = Ed25519PrivateKey.generate()
    doc["signature"] = base64.b64encode(private.sign(_canonical(doc))).decode()
    register.write_text(json.dumps(doc))
    public.write_bytes(private.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    ))
    with pytest.raises(SplitValidationError, match="role mismatch"):
        validate_signed_source_custody(split, register, public, manifests, annotations)


def test_rejects_modified_original_manifest(tmp_path):
    split, register, public, manifests, annotations = _fixture(tmp_path)
    (manifests / "batch-test.json").write_text('{"batch_id":"batch-test","dataset_role":"train"}')
    with pytest.raises(SplitValidationError, match="manifest digest mismatch"):
        validate_signed_source_custody(split, register, public, manifests, annotations)


def test_rejects_modified_annotation_export(tmp_path):
    split, register, public, manifests, annotations = _fixture(tmp_path)
    (annotations / "batch-val.jsonl").write_text("altered\n")
    with pytest.raises(SplitValidationError, match="annotation digest mismatch"):
        validate_signed_source_custody(split, register, public, manifests, annotations)


def test_rejects_pilot_batch_in_evaluation_split(tmp_path):
    split, register, public, manifests, annotations = _fixture(tmp_path)
    doc = json.loads(register.read_text())
    doc["batches"][0]["dataset_role"] = "pilot"
    doc.pop("signature")
    private = Ed25519PrivateKey.generate()
    doc["signature"] = base64.b64encode(private.sign(_canonical(doc))).decode()
    register.write_text(json.dumps(doc))
    public.write_bytes(private.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    ))
    with pytest.raises(SplitValidationError, match="role mismatch"):
        validate_signed_source_custody(split, register, public, manifests, annotations)
