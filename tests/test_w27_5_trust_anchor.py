from __future__ import annotations
import base64, concurrent.futures, hashlib, json, sqlite3
import pytest
pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from imia.w27_5_trust_anchor import (SQLiteTrustAnchor, TrustAnchorError,
    create_anchor_update_request, pin_from_anchor_receipt, verify_anchor_receipt)


def setup_anchor(tmp_path):
    root, admin, service = (Ed25519PrivateKey.generate() for _ in range(3))
    fp = hashlib.sha256(root.public_key().public_bytes_raw()).hexdigest()
    anchor = SQLiteTrustAnchor(database=tmp_path/"anchor.db",
        authorization_public_key=admin.public_key(), receipt_private_key=service)
    return root, admin, service, fp, anchor


def request(root, admin, rid, oldseq, oldhash, newhash):
    fp = hashlib.sha256(root.public_key().public_bytes_raw()).hexdigest()
    return create_anchor_update_request(request_id=rid, root_fingerprint=fp,
        expected_sequence=oldseq, expected_snapshot_sha256=oldhash,
        next_sequence=oldseq+1, next_snapshot_sha256=newhash,
        authorization_private_key=admin)


def test_signed_cas_receipt_and_w27_4_pin_conversion(tmp_path):
    root, admin, service, fp, anchor = setup_anchor(tmp_path)
    receipt = anchor.compare_and_swap(request=request(root,admin,"r1",0,None,"a"*64))
    assert verify_anchor_receipt(receipt=receipt, receipt_public_key=service.public_key())["valid"]
    assert pin_from_anchor_receipt(receipt=receipt, receipt_public_key=service.public_key(),
        expected_root_fingerprint=fp) == {"sequence":1,"snapshot_sha256":"a"*64}
    assert anchor.verify_history(root_fingerprint=fp)["valid"]


def test_stale_fork_rejected(tmp_path):
    root, admin, service, fp, anchor = setup_anchor(tmp_path)
    anchor.compare_and_swap(request=request(root,admin,"r1",0,None,"a"*64))
    with pytest.raises(TrustAnchorError, match="compare-and-swap"):
        anchor.compare_and_swap(request=request(root,admin,"r2",0,None,"b"*64))


def test_idempotency_and_request_id_reuse_rejection(tmp_path):
    root, admin, service, fp, anchor = setup_anchor(tmp_path)
    req = request(root,admin,"same",0,None,"a"*64)
    assert anchor.compare_and_swap(request=req) == anchor.compare_and_swap(request=req)
    with pytest.raises(TrustAnchorError, match="already used"):
        anchor.compare_and_swap(request=request(root,admin,"same",0,None,"b"*64))


def test_tampering_and_wrong_admin_are_rejected(tmp_path):
    root, admin, service, fp, anchor = setup_anchor(tmp_path)
    req = request(root,admin,"r1",0,None,"a"*64)
    with pytest.raises(TrustAnchorError):
        anchor.compare_and_swap(request=dict(req,next_snapshot_sha256="b"*64))
    other = Ed25519PrivateKey.generate()
    with pytest.raises(TrustAnchorError):
        anchor.compare_and_swap(request=request(root,other,"r2",0,None,"b"*64))


def test_sql_append_only_guards_and_reopen_verification(tmp_path):
    root, admin, service, fp, anchor = setup_anchor(tmp_path)
    anchor.compare_and_swap(request=request(root,admin,"r1",0,None,"a"*64))
    c=sqlite3.connect(tmp_path/"anchor.db")
    try:
        with pytest.raises(sqlite3.IntegrityError,match="append-only"):
            c.execute("UPDATE anchor_events SET snapshot_sha256=?",("b"*64,))
        with pytest.raises(sqlite3.IntegrityError,match="append-only"):
            c.execute("DELETE FROM anchor_events")
    finally: c.close()
    reopened=SQLiteTrustAnchor(database=tmp_path/"anchor.db",
        authorization_public_key=admin.public_key(),receipt_private_key=service)
    assert reopened.verify_history(root_fingerprint=fp)["valid"]


def test_concurrent_genesis_cas_has_exactly_one_winner(tmp_path):
    root, admin, service, fp, anchor = setup_anchor(tmp_path)
    reqs=[request(root,admin,"a",0,None,"a"*64),request(root,admin,"b",0,None,"b"*64)]
    def submit(req):
        try: return anchor.compare_and_swap(request=req)
        except TrustAnchorError: return None
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        outcomes=list(pool.map(submit,reqs))
    assert sum(x is not None for x in outcomes)==1


def test_invalid_sequence_and_memory_database_rejected(tmp_path):
    root, admin, service, fp, anchor = setup_anchor(tmp_path)
    with pytest.raises(TrustAnchorError):
        create_anchor_update_request(request_id="x",root_fingerprint=fp,
            expected_sequence=0,expected_snapshot_sha256=None,next_sequence=2,
            next_snapshot_sha256="a"*64,authorization_private_key=admin)
    with pytest.raises(TrustAnchorError,match="filesystem"):
        SQLiteTrustAnchor(database=":memory:",authorization_public_key=admin.public_key(),
            receipt_private_key=service)


def _signed_receipt(service, **changes):
    receipt = {
        "schema": "imia.w27-5-anchor-receipt.v1",
        "request_id": "receipt-1",
        "request_payload_sha256": "a" * 64,
        "service_key_fingerprint": hashlib.sha256(service.public_key().public_bytes_raw()).hexdigest(),
        "root_fingerprint": "b" * 64,
        "expected_sequence": 0,
        "expected_snapshot_sha256": None,
        "next_sequence": 1,
        "next_snapshot_sha256": "c" * 64,
        "previous_event_sha256": None,
    }
    receipt.update(changes)
    unsigned = dict(receipt)
    receipt["receipt_sha256"] = hashlib.sha256(
        json.dumps(
            unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode("utf-8")
    ).hexdigest()
    signed = dict(unsigned, receipt_sha256=receipt["receipt_sha256"])
    receipt["receipt_signature"] = base64.b64encode(
        service.sign(
            __import__("json").dumps(
                signed, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
            ).encode("utf-8")
        )
    ).decode("ascii")
    return receipt


@pytest.mark.parametrize(
    "changes",
    [
        {"expected_sequence": True, "next_sequence": 2},
        {"expected_sequence": -1, "next_sequence": 0},
        {"next_sequence": True},
        {"expected_sequence": 0, "expected_snapshot_sha256": "d" * 64},
        {"expected_sequence": 1, "expected_snapshot_sha256": None, "next_sequence": 2},
        {"request_id": ""},
        {"request_payload_sha256": "not-a-digest"},
        {"previous_event_sha256": "not-a-digest"},
    ],
)
def test_signed_receipt_with_malformed_schema_fields_is_rejected(changes):
    service = Ed25519PrivateKey.generate()
    receipt = _signed_receipt(service, **changes)

    result = verify_anchor_receipt(
        receipt=receipt, receipt_public_key=service.public_key()
    )

    assert not result["valid"]
    assert result["errors"]



def test_history_rejects_signed_receipt_transplanted_from_another_root(tmp_path):
    root_a, root_b, admin, service = (
        Ed25519PrivateKey.generate() for _ in range(4)
    )
    fp_a = hashlib.sha256(root_a.public_key().public_bytes_raw()).hexdigest()
    fp_b = hashlib.sha256(root_b.public_key().public_bytes_raw()).hexdigest()
    anchor = SQLiteTrustAnchor(
        database=tmp_path / "anchor.db",
        authorization_public_key=admin.public_key(),
        receipt_private_key=service,
    )
    receipt_a = anchor.compare_and_swap(request=create_anchor_update_request(
        request_id="root-a", root_fingerprint=fp_a, expected_sequence=0,
        expected_snapshot_sha256=None, next_sequence=1,
        next_snapshot_sha256="a" * 64, authorization_private_key=admin,
    ))
    receipt_b = anchor.compare_and_swap(request=create_anchor_update_request(
        request_id="root-b", root_fingerprint=fp_b, expected_sequence=0,
        expected_snapshot_sha256=None, next_sequence=1,
        next_snapshot_sha256="a" * 64, authorization_private_key=admin,
    ))
    assert receipt_a["receipt_sha256"] != receipt_b["receipt_sha256"]

    # Simulate privileged database tampering that bypasses the SQLite triggers.
    connection = sqlite3.connect(tmp_path / "anchor.db")
    try:
        connection.execute("DROP TRIGGER anchor_no_update")
        connection.execute(
            "UPDATE anchor_events SET receipt_json=?, receipt_sha256=? WHERE root_fingerprint=?",
            (json.dumps(receipt_b, sort_keys=True, separators=(",", ":")),
             receipt_b["receipt_sha256"], fp_a),
        )
        connection.commit()
    finally:
        connection.close()

    result = anchor.verify_history(root_fingerprint=fp_a)
    assert not result["valid"]
    assert any("root" in error for error in result["errors"])
