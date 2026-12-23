import importlib.util
import json
from pathlib import Path
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location("tic_test_evaluation_registry",ROOT/"scripts"/"tic_test_evaluation_registry.py")
MODULE=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

def fixture(tmp):
    private=Ed25519PrivateKey.generate()
    public=tmp/"trusted.pem"
    public.write_bytes(private.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
    ledgers=tmp/"ledgers"; ledgers.mkdir()
    ledger={"ledger_id":"ledger-001","split_id":"split-A"}
    lp=ledgers/"ledger-001.json"; lp.write_text(json.dumps(ledger))
    entry=MODULE.sign_registry_entry({"sequence":1,"split_id":"split-A","ledger_id":"ledger-001",
      "ledger_sha256":MODULE.sha256_bytes(lp.read_bytes()),"previous_entry_sha256":None,
      "registered_at":"2026-12-23T14:00:00Z","signer_id":"custodian"},private)
    data={"registry_version":"tic-test-evaluation-registry-v1","registry_id":"registry-main","entries":[entry]}
    path=tmp/"registry.json"; path.write_text(json.dumps(data))
    return {"private":private,"public":public,"ledgers":ledgers,"path":path,"data":data,"ledger":lp}

def validate(f):
    return MODULE.validate_evaluation_registry(f["path"],f["public"],f["ledgers"])

def test_valid_registry(tmp_path):
    result=validate(fixture(tmp_path))
    assert result["validation_status"]=="valid"
    assert result["entry_count"]==1
    assert result["global_uniqueness_enforced"] is False

def test_duplicate_split_rejected(tmp_path):
    f=fixture(tmp_path); first=f["data"]["entries"][0]
    lp=f["ledgers"]/"ledger-002.json"
    lp.write_text(json.dumps({"ledger_id":"ledger-002","split_id":"split-A"}))
    second=MODULE.sign_registry_entry({"sequence":2,"split_id":"split-A","ledger_id":"ledger-002",
      "ledger_sha256":MODULE.sha256_bytes(lp.read_bytes()),
      "previous_entry_sha256":MODULE.entry_digest(first),"registered_at":"2026-12-23T15:00:00Z",
      "signer_id":"custodian"},f["private"])
    f["data"]["entries"].append(second); f["path"].write_text(json.dumps(f["data"]))
    with pytest.raises(MODULE.RegistryError,match="duplicate test split"): validate(f)

def test_broken_chain_rejected(tmp_path):
    f=fixture(tmp_path); f["data"]["entries"][0]["previous_entry_sha256"]="0"*64
    f["path"].write_text(json.dumps(f["data"]))
    with pytest.raises(MODULE.RegistryError,match="hash chain"): validate(f)

def test_tampered_signature_rejected(tmp_path):
    f=fixture(tmp_path); f["data"]["entries"][0]["signer_id"]="spoofed"
    f["path"].write_text(json.dumps(f["data"]))
    with pytest.raises(MODULE.RegistryError,match="signature"): validate(f)

def test_changed_ledger_rejected(tmp_path):
    f=fixture(tmp_path); f["ledger"].write_text('{"ledger_id":"ledger-001","split_id":"split-A","extra":1}')
    with pytest.raises(MODULE.RegistryError,match="digest mismatch"): validate(f)

def test_duplicate_ledger_id_rejected(tmp_path):
    f=fixture(tmp_path); first=f["data"]["entries"][0]
    second=MODULE.sign_registry_entry({"sequence":2,"split_id":"split-B","ledger_id":"ledger-001",
      "ledger_sha256":first["ledger_sha256"],"previous_entry_sha256":MODULE.entry_digest(first),
      "registered_at":"2026-12-23T15:00:00Z","signer_id":"custodian"},f["private"])
    f["data"]["entries"].append(second); f["path"].write_text(json.dumps(f["data"]))
    with pytest.raises(MODULE.RegistryError,match="duplicate ledger ID"): validate(f)
