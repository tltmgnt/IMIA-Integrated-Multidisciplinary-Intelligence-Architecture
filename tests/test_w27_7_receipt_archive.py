from __future__ import annotations

import json
import hashlib
import base64
import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_5_trust_anchor import SQLiteTrustAnchor, create_anchor_update_request, _canonical
from imia.w27_7_receipt_archive import (
    ReceiptArchiveError, create_receipt_archive, verify_receipt_archive,
    write_receipt_archive, read_receipt_archive, classify_receipt_recovery,
)


def _setup(tmp_path):
    root, admin, service = (Ed25519PrivateKey.generate() for _ in range(3))
    root_fp = hashlib.sha256(root.public_key().public_bytes_raw()).hexdigest()
    anchor = SQLiteTrustAnchor(database=tmp_path / "anchor.db",
        authorization_public_key=admin.public_key(), receipt_private_key=service)
    return root, admin, service, root_fp, anchor


def _append(anchor, root, admin, root_fp, request_id, seq, prior, digest):
    request = create_anchor_update_request(request_id=request_id, root_fingerprint=root_fp,
        expected_sequence=seq, expected_snapshot_sha256=prior, next_sequence=seq + 1,
        next_snapshot_sha256=digest, authorization_private_key=admin)
    return anchor.compare_and_swap(request=request)


def test_create_verify_write_and_read_complete_external_archive(tmp_path):
    root, admin, service, fp, anchor = _setup(tmp_path)
    first = _append(anchor, root, admin, fp, "r1", 0, None, "a" * 64)
    second = _append(anchor, root, admin, fp, "r2", 1, "a" * 64, "b" * 64)
    archive = create_receipt_archive(root_fingerprint=fp, receipts=[first, second],
                                     service_public_key=service.public_key())
    checked = verify_receipt_archive(archive=archive, service_public_key=service.public_key())
    assert checked["valid"] and checked["head_sequence"] == 2
    assert checked["head_snapshot_sha256"] == "b" * 64
    path = tmp_path / "independent-copy" / "receipts.json"
    path.parent.mkdir()
    written = write_receipt_archive(archive=archive, destination=path,
                                    service_public_key=service.public_key())
    assert written["written"] and path.exists()
    loaded = read_receipt_archive(source=path, service_public_key=service.public_key())
    assert loaded["verification"]["valid"]
    assert loaded["archive"] == archive


def test_archive_never_overwrites_existing_retained_copy(tmp_path):
    _, _, service, fp, anchor = _setup(tmp_path)
    archive = create_receipt_archive(root_fingerprint=fp, receipts=[],
                                     service_public_key=service.public_key())
    path = tmp_path / "receipts.json"
    path.write_text("keep-original")
    with pytest.raises(ReceiptArchiveError, match="overwrite"):
        write_receipt_archive(archive=archive, destination=path,
                              service_public_key=service.public_key())
    assert path.read_text() == "keep-original"


@pytest.mark.parametrize("mutation,match", [
    ("reverse", "sequence gap or replay"),
    ("remove", "sequence gap or replay"),
    ("duplicate", "request ID missing or repeated"),
    ("root", "another root"),
])
def test_archive_rejects_replay_reorder_omission_and_wrong_root(tmp_path, mutation, match):
    root, admin, service, fp, anchor = _setup(tmp_path)
    a = _append(anchor, root, admin, fp, "r1", 0, None, "a" * 64)
    b = _append(anchor, root, admin, fp, "r2", 1, "a" * 64, "b" * 64)
    receipts = [a, b]
    archive_root = fp
    if mutation == "reverse":
        receipts = [b, a]
    elif mutation == "remove":
        receipts = [b]
    elif mutation == "duplicate":
        duplicate = dict(b)
        duplicate["request_id"] = a["request_id"]
        duplicate.pop("receipt_sha256")
        duplicate.pop("receipt_signature")
        duplicate["receipt_sha256"] = hashlib.sha256(_canonical(duplicate)).hexdigest()
        duplicate["receipt_signature"] = base64.b64encode(
            service.sign(_canonical(duplicate))).decode("ascii")
        receipts = [a, duplicate]
    elif mutation == "root":
        archive_root = "f" * 64
    with pytest.raises(ReceiptArchiveError, match=match):
        create_receipt_archive(root_fingerprint=archive_root, receipts=receipts,
                               service_public_key=service.public_key())


def test_archive_digest_and_signed_receipt_tampering_fail(tmp_path):
    root, admin, service, fp, anchor = _setup(tmp_path)
    receipt = _append(anchor, root, admin, fp, "r1", 0, None, "a" * 64)
    archive = create_receipt_archive(root_fingerprint=fp, receipts=[receipt],
                                     service_public_key=service.public_key())
    altered = dict(archive, receipt_count=0)
    assert not verify_receipt_archive(archive=altered, service_public_key=service.public_key())["valid"]
    altered = dict(archive)
    altered["receipts"] = [dict(receipt, next_snapshot_sha256="c" * 64)]
    assert not verify_receipt_archive(archive=altered, service_public_key=service.public_key())["valid"]


def test_duplicate_json_keys_rejected_on_read(tmp_path):
    _, _, service, _, _ = _setup(tmp_path)
    path = tmp_path / "dupe.json"
    path.write_text('{"schema":"x","schema":"y"}')
    with pytest.raises(ReceiptArchiveError, match="duplicate JSON key"):
        read_receipt_archive(source=path, service_public_key=service.public_key())


def test_recovery_comparison_is_fail_closed_and_never_mutates(tmp_path):
    root, admin, service, fp, anchor = _setup(tmp_path)
    receipt = _append(anchor, root, admin, fp, "r1", 0, None, "a" * 64)
    archive = create_receipt_archive(root_fingerprint=fp, receipts=[receipt],
                                     service_public_key=service.public_key())
    verified = verify_receipt_archive(archive=archive, service_public_key=service.public_key())
    assert classify_receipt_recovery(archive_verification=verified, local_sequence=1,
        local_snapshot_sha256="a" * 64)["state"] == "SYNCHRONIZED"
    assert classify_receipt_recovery(archive_verification=verified, local_sequence=0,
        local_snapshot_sha256=None)["state"] == "ARCHIVE_AHEAD_ONE"
    assert classify_receipt_recovery(archive_verification=verified, local_sequence=2,
        local_snapshot_sha256="b" * 64)["state"] == "LOCAL_AHEAD_ONE"
    assert classify_receipt_recovery(archive_verification=verified, local_sequence=3,
        local_snapshot_sha256="c" * 64)["state"] == "DIVERGED"
    with pytest.raises(ReceiptArchiveError, match="verified"):
        classify_receipt_recovery(archive_verification={"valid": False},
            local_sequence=0, local_snapshot_sha256=None)


def test_deeply_nested_archive_json_is_rejected_as_archive_error(tmp_path):
    _, _, service, _, _ = _setup(tmp_path)
    path = tmp_path / "overdeep.json"
    path.write_text("[" * 1200 + "0" + "]" * 1200)
    with pytest.raises(ReceiptArchiveError, match="not valid UTF-8 JSON"):
        read_receipt_archive(source=path, service_public_key=service.public_key())


@pytest.mark.parametrize("bad_count", [1.0, True, -1])
def test_archive_receipt_count_must_be_nonnegative_integer(tmp_path, bad_count):
    root, admin, service, fp, anchor = _setup(tmp_path)
    receipt = _append(anchor, root, admin, fp, "r1", 0, None, "a" * 64)
    archive = create_receipt_archive(root_fingerprint=fp, receipts=[receipt],
                                     service_public_key=service.public_key())
    malformed = dict(archive, receipt_count=bad_count)
    result = verify_receipt_archive(archive=malformed, service_public_key=service.public_key())
    assert not result["valid"]
    assert "archive receipts/count are malformed" in result["errors"][0]
