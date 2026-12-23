import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "tic_test_evaluation.py"
SPEC = importlib.util.spec_from_file_location("tic_test_evaluation", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def _fixture(tmp_path):
    private = Ed25519PrivateKey.generate()
    evaluator_private = Ed25519PrivateKey.generate()
    public_path = tmp_path / "custodian-trusted.pem"
    evaluator_public_path = tmp_path / "evaluator-trusted.pem"
    public_path.write_bytes(private.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    evaluator_public_path.write_bytes(evaluator_private.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    split = {
        "split_id": "heldout-v1",
        "assignments": [
            {"item_id": "train-1", "split": "train"},
            {"item_id": "test-1", "split": "test"},
            {"item_id": "test-2", "split": "test"},
        ],
    }
    split_path = tmp_path / "split.json"
    split_path.write_text(json.dumps(split), encoding="utf-8")
    inventory_path = tmp_path / "test-inventory.jsonl"
    inventory_raw = b'{"item_id":"test-1"}\n{"item_id":"test-2"}\n'
    inventory_path.write_bytes(inventory_raw)
    candidate_path = tmp_path / "candidate.bin"
    candidate_path.write_bytes(b"locked candidate bytes")
    report_path = tmp_path / "report.json"
    report_path.write_text('{"metrics":{"alpha":0.8}}', encoding="utf-8")
    auth = MODULE.sign_event({
        "event_type": "access_authorized", "sequence": 1,
        "previous_event_sha256": None, "custodian_id": "custodian-01", "evaluator_id": "reviewer-01",
        "ledger_id": "eval-ledger-001", "split_id": "heldout-v1",
        "purpose": "single_final_test_evaluation",
        "authorized_at": "2026-12-23T12:00:00Z",
        "candidate_sha256": MODULE.sha256_bytes(candidate_path.read_bytes()),
        "protocol_version": "tic-eval-v1",
        "preregistered_metric_ids": ["alpha"],
    }, private)
    auth_digest = MODULE.signed_event_digest(auth)
    evaluation = MODULE.sign_event({
        "event_type": "evaluation_completed", "sequence": 2,
        "previous_event_sha256": auth_digest,
        "authorization_event_sha256": auth_digest,
        "evaluator_id": "reviewer-01",
        "evaluated_at": "2026-12-23T13:00:00Z",
        "candidate_sha256": MODULE.sha256_bytes(candidate_path.read_bytes()),
        "protocol_version": "tic-eval-v1",
        "metrics": {"alpha": 0.8},
        "report_sha256": MODULE.sha256_bytes(report_path.read_bytes()),
    }, evaluator_private)
    ledger = {
        "ledger_version": "tic-test-evaluation-ledger-v2",
        "ledger_id": "eval-ledger-001",
        "split_id": "heldout-v1",
        "split_manifest_sha256": MODULE.sha256_bytes(split_path.read_bytes()),
        "test_inventory_sha256": MODULE.sha256_bytes(inventory_raw),
        "events": [auth, evaluation],
    }
    ledger_path = tmp_path / "ledger.json"
    ledger_path.write_text(json.dumps(ledger), encoding="utf-8")
    return {
        "private": private, "evaluator_private": evaluator_private, "public": public_path, "evaluator_public": evaluator_public_path, "split": split_path,
        "inventory": inventory_path, "candidate": candidate_path,
        "report": report_path, "ledger": ledger_path, "data": ledger,
    }


def _validate(f):
    return MODULE.validate_test_evaluation_ledger(
        f["ledger"], f["public"], f["evaluator_public"], f["split"], f["inventory"],
        f["candidate"], f["report"],
    )


def test_valid_one_time_evaluation_ledger(tmp_path):
    result = _validate(_fixture(tmp_path))
    assert result["validation_status"] == "valid"
    assert result["evaluation_count"] == 1
    assert result["reported_metric_ids"] == ["alpha"]


def test_rejects_second_evaluation_event(tmp_path):
    f = _fixture(tmp_path)
    f["data"]["events"].append(dict(f["data"]["events"][1]))
    f["ledger"].write_text(json.dumps(f["data"]), encoding="utf-8")
    with pytest.raises(MODULE.EvaluationLedgerError, match="schema validation"):
        _validate(f)


def test_rejects_candidate_changed_after_preregistration(tmp_path):
    f = _fixture(tmp_path)
    f["candidate"].write_bytes(b"changed candidate")
    with pytest.raises(MODULE.EvaluationLedgerError, match="candidate artifact digest"):
        _validate(f)


def test_rejects_unregistered_metric(tmp_path):
    f = _fixture(tmp_path)
    auth, evaluation = f["data"]["events"]
    changed = dict(evaluation)
    changed["metrics"] = {"alpha": 0.8, "new_metric": 0.1}
    changed.pop("signature")
    signed = MODULE.sign_event(changed, f["evaluator_private"])
    f["data"]["events"][1] = signed
    f["ledger"].write_text(json.dumps(f["data"]), encoding="utf-8")
    with pytest.raises(MODULE.EvaluationLedgerError, match="metric IDs"):
        _validate(f)


def test_rejects_broken_event_chain(tmp_path):
    f = _fixture(tmp_path)
    f["data"]["events"][1]["previous_event_sha256"] = "0" * 64
    f["data"]["events"][1] = MODULE.sign_event(
        {k: v for k, v in f["data"]["events"][1].items() if k != "signature"},
        f["evaluator_private"],
    )
    f["ledger"].write_text(json.dumps(f["data"]), encoding="utf-8")
    with pytest.raises(MODULE.EvaluationLedgerError, match="hash chain"):
        _validate(f)


def test_rejects_test_inventory_mismatch(tmp_path):
    f = _fixture(tmp_path)
    f["inventory"].write_text('{"item_id":"train-1"}\n', encoding="utf-8")
    with pytest.raises(MODULE.EvaluationLedgerError, match="test inventory digest"):
        _validate(f)


def test_rejects_tampered_signature(tmp_path):
    f = _fixture(tmp_path)
    f["data"]["events"][0]["evaluator_id"] = "attacker"
    f["ledger"].write_text(json.dumps(f["data"]), encoding="utf-8")
    with pytest.raises(MODULE.EvaluationLedgerError, match="signature verification"):
        _validate(f)


def test_rejects_report_artifact_tampering(tmp_path):
    f = _fixture(tmp_path)
    f["report"].write_text("tampered", encoding="utf-8")
    with pytest.raises(MODULE.EvaluationLedgerError, match="report digest"):
        _validate(f)


def test_rejects_same_custodian_and_evaluator_identity(tmp_path):
    f = _fixture(tmp_path)
    auth = dict(f["data"]["events"][0])
    auth["custodian_id"] = auth["evaluator_id"]
    f["data"]["events"][0] = MODULE.sign_event(auth, f["private"])
    f["ledger"].write_text(json.dumps(f["data"]), encoding="utf-8")
    with pytest.raises(MODULE.EvaluationLedgerError, match="custodian and evaluator identities"):
        _validate(f)


def test_rejects_same_trusted_key_for_both_roles(tmp_path):
    f = _fixture(tmp_path)
    with pytest.raises(MODULE.EvaluationLedgerError, match="keys must be distinct"):
        MODULE.validate_test_evaluation_ledger(f["ledger"], f["public"], f["public"], f["split"], f["inventory"], f["candidate"], f["report"])


def test_rejects_authorization_ledger_id_mismatch(tmp_path):
    f = _fixture(tmp_path)
    f["data"]["ledger_id"] = "other-ledger"
    f["ledger"].write_text(json.dumps(f["data"]), encoding="utf-8")
    with pytest.raises(MODULE.EvaluationLedgerError, match="authorization event ledger ID"):
        _validate(f)


def test_rejects_authorization_split_id_mismatch(tmp_path):
    f = _fixture(tmp_path)
    f["data"]["split_id"] = "other-split"
    f["ledger"].write_text(json.dumps(f["data"]), encoding="utf-8")
    with pytest.raises(MODULE.EvaluationLedgerError, match="authorization event split ID"):
        _validate(f)
