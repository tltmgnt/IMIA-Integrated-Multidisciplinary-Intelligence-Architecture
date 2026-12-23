import hashlib
import importlib.util
from datetime import datetime, timezone
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "tic_test_release_gateway", ROOT / "scripts" / "tic_test_release_gateway.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def _keypair(tmp, name):
    key = Ed25519PrivateKey.generate()
    private = tmp / f"{name}-private.pem"
    public = tmp / f"{name}-public.pem"
    private.write_bytes(key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ))
    public.write_bytes(key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
    ))
    return private, public


def _release(args):
    return MODULE.release_inventory(**{
        key: value for key, value in args.items()
        if not key.endswith("_private_key_path")
    })


def _fixture(tmp):
    custodian_private, custodian_public = _keypair(tmp, "custodian")
    evaluator_private, evaluator_public = _keypair(tmp, "evaluator")
    root = tmp / "restricted"
    root.mkdir()
    inventory = root / "test.jsonl"
    inventory.write_bytes(b'{"item_id":"test-1"}\n')
    now = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)
    candidate = root / "candidate.bin"
    candidate.write_bytes(b"frozen candidate")
    split = root / "split.json"
    split.write_text('{"split_id":"split-001","assignments":[]}', encoding="utf-8")
    authorization = {
        "event_type": "access_authorized", "sequence": 1,
        "previous_event_sha256": None, "custodian_id": "custodian-1",
        "evaluator_id": "evaluator-1", "purpose": "single_final_test_evaluation",
        "authorized_at": "2026-12-23T11:58:00Z",
        "candidate_sha256": hashlib.sha256(candidate.read_bytes()).hexdigest(),
        "protocol_version": "protocol-v1", "preregistered_metric_ids": ["alpha"],
        "ledger_id": "ledger-001", "split_id": "split-001",
    }
    private_key = serialization.load_pem_private_key(custodian_private.read_bytes(), password=None)
    authorization["signature"] = __import__("base64").b64encode(
        private_key.sign(MODULE._canonical(authorization))
    ).decode("ascii")
    token = MODULE.issue_release_token(
        token_id="release-001", ledger_id="ledger-001", split_id="split-001",
        authorization_event_sha256=hashlib.sha256(MODULE._canonical(authorization)).hexdigest(),
        split_manifest_sha256=hashlib.sha256(split.read_bytes()).hexdigest(),
        protocol_version="protocol-v1",
        inventory_sha256=hashlib.sha256(inventory.read_bytes()).hexdigest(),
        candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(), custodian_id="custodian-1",
        evaluator_id="evaluator-1", issued_at="2026-12-23T11:59:00Z",
        expires_at="2026-12-23T12:05:00Z",
        custodian_private_key_path=custodian_private,
        evaluator_private_key_path=evaluator_private,
    )
    args = dict(
        token=token, authorization_event=authorization, ledger_id="ledger-001",
        custodian_public_key_path=custodian_public, evaluator_public_key_path=evaluator_public,
        database_path=tmp / "gateway.sqlite", split_manifest_path=split, candidate_path=candidate,
        inventory_path=inventory, allowed_root=root, now=now,
    )
    args["custodian_private_key_path"] = custodian_private
    args["evaluator_private_key_path"] = evaluator_private
    return args, inventory, root


def test_dual_signed_token_releases_inventory_once(tmp_path):
    args, inventory, _ = _fixture(tmp_path)
    assert _release(args) == inventory.read_bytes()
    with pytest.raises(MODULE.ReleaseGatewayError, match="already been consumed"):
        _release(args)


def test_rejects_tampered_token(tmp_path):
    args, _, _ = _fixture(tmp_path)
    args["token"]["payload"]["split_id"] = "other"
    with pytest.raises(MODULE.ReleaseGatewayError, match="signature verification"):
        _release(args)


def test_rejects_inventory_outside_release_root(tmp_path):
    args, inventory, root = _fixture(tmp_path)
    outside = tmp_path / "outside.jsonl"
    outside.write_bytes(inventory.read_bytes())
    args["inventory_path"] = outside
    with pytest.raises(MODULE.ReleaseGatewayError, match="beneath"):
        _release(args)



@pytest.mark.parametrize("artifact_key,filename", [
    ("split_manifest_path", "outside-split.json"),
    ("candidate_path", "outside-candidate.bin"),
])
def test_rejects_split_or_candidate_outside_release_root(tmp_path, artifact_key, filename):
    args, _, _ = _fixture(tmp_path)
    outside = tmp_path / filename
    outside.write_bytes(args[artifact_key].read_bytes())
    args[artifact_key] = outside
    with pytest.raises(MODULE.ReleaseGatewayError, match="beneath"):
        _release(args)


def test_rejects_symlinked_candidate_escaping_release_root(tmp_path):
    args, _, _ = _fixture(tmp_path)
    outside = tmp_path / "external-candidate.bin"
    outside.write_bytes(args["candidate_path"].read_bytes())
    link = args["allowed_root"] / "candidate-link.bin"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable on this platform")
    args["candidate_path"] = link
    with pytest.raises(MODULE.ReleaseGatewayError, match="beneath"):
        _release(args)


def test_rejects_directory_as_release_artifact(tmp_path):
    args, _, _ = _fixture(tmp_path)
    directory = args["allowed_root"] / "candidate-directory"
    directory.mkdir()
    args["candidate_path"] = directory
    with pytest.raises(MODULE.ReleaseGatewayError, match="regular file"):
        _release(args)

def test_rejects_expired_token(tmp_path):
    args, _, _ = _fixture(tmp_path)
    args["now"] = datetime(2026, 12, 23, 12, 6, tzinfo=timezone.utc)
    with pytest.raises(MODULE.ReleaseGatewayError, match="not currently valid"):
        _release(args)


def test_rejects_duplicate_token_id_even_with_distinct_database_writers(tmp_path):
    args, _, _ = _fixture(tmp_path)
    _release(args)
    with pytest.raises(MODULE.ReleaseGatewayError, match="already been consumed"):
        _release(args)


def test_rejects_inventory_digest_mismatch(tmp_path):
    args, inventory, _ = _fixture(tmp_path)
    inventory.write_text('{"item_id":"changed"}\n', encoding="utf-8")
    with pytest.raises(MODULE.ReleaseGatewayError, match="digest mismatch"):
        _release(args)


def test_rejects_same_signing_key_for_both_roles(tmp_path):
    custodian_private, _ = _keypair(tmp_path, "same")
    with pytest.raises(MODULE.ReleaseGatewayError, match="keys must be distinct"):
        MODULE.issue_release_token(
            token_id="x", ledger_id="l", split_id="s", authorization_event_sha256="c" * 64,
            split_manifest_sha256="d" * 64, protocol_version="p", inventory_sha256="b" * 64,
            candidate_sha256="a" * 64, custodian_id="c", evaluator_id="e",
            issued_at="2026-12-23T11:59:00Z", expires_at="2026-12-23T12:05:00Z",
            custodian_private_key_path=custodian_private,
            evaluator_private_key_path=custodian_private,
        )


def test_rejects_authorization_event_with_missing_preregistration_fields(tmp_path):
    args, _, _ = _fixture(tmp_path)
    args["authorization_event"].pop("ledger_id")
    with pytest.raises(MODULE.ReleaseGatewayError, match="invalid structure"):
        _release(args)


def test_rejects_authorization_event_with_duplicate_metric_ids(tmp_path):
    args, _, _ = _fixture(tmp_path)
    args["authorization_event"]["preregistered_metric_ids"] = ["alpha", "alpha"]
    with pytest.raises(MODULE.ReleaseGatewayError, match="preregistration requirements"):
        _release(args)


def test_authorization_event_key_order_is_canonical_equivalent(tmp_path):
    args, inventory, _ = _fixture(tmp_path)
    args["authorization_event"] = dict(reversed(list(args["authorization_event"].items())))
    assert _release(args) == inventory.read_bytes()


def test_rejects_tampered_signed_authorization_event(tmp_path):
    args, _, _ = _fixture(tmp_path)
    args["authorization_event"]["authorized_at"] = "2026-12-23T11:57:00Z"
    with pytest.raises(MODULE.ReleaseGatewayError, match="signed authorization event digest"):
        _release(args)


def test_rejects_non_object_split_manifest(tmp_path):
    args, _, _ = _fixture(tmp_path)
    args["split_manifest_path"].write_text("[]", encoding="utf-8")
    payload = args["token"]["payload"]
    args["token"] = MODULE.issue_release_token(
        token_id=payload["token_id"], ledger_id=payload["ledger_id"],
        split_id=payload["split_id"],
        authorization_event_sha256=payload["authorization_event_sha256"],
        split_manifest_sha256=hashlib.sha256(b"[]").hexdigest(),
        protocol_version=payload["protocol_version"],
        inventory_sha256=payload["inventory_sha256"],
        candidate_sha256=payload["candidate_sha256"],
        custodian_id=payload["custodian_id"], evaluator_id=payload["evaluator_id"],
        issued_at=payload["issued_at"], expires_at=payload["expires_at"],
        custodian_private_key_path=args["custodian_private_key_path"],
        evaluator_private_key_path=args["evaluator_private_key_path"],
    )
    with pytest.raises(MODULE.ReleaseGatewayError, match="must be a JSON object"):
        MODULE.release_inventory(**{
            key: value for key, value in args.items()
            if not key.endswith("_private_key_path")
        })
