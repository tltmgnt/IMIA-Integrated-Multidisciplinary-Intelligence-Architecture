from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.approval_policy import create_signed_approval_policy_snapshot
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor
from imia.approval_policy_state import _root_fingerprint, read_approval_policy_head

_CRASH_AFTER_ANCHOR_CAS = r"""
import json
import os
import sys
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
import imia.approval_policy_anchor as subject
from imia.approval_policy_anchor import accept_policy_with_monotonic_anchor
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

anchor_path, state_path, snapshot_path, public_key_path = sys.argv[1:]
snapshot = json.loads(Path(snapshot_path).read_text(encoding="utf-8"))
public_key = Ed25519PublicKey.from_public_bytes(Path(public_key_path).read_bytes())
def terminate_before_local_commit(**kwargs):
    os._exit(73)
subject.accept_signed_approval_policy_snapshot = terminate_before_local_commit
accept_policy_with_monotonic_anchor(
    anchor=SQLiteHostMonotonicAnchor(anchor_path),
    database=state_path,
    snapshot=snapshot,
    trusted_root_public_key=public_key,
    verification_time="2026-12-30T00:00:00Z",
    expected_anchor_sequence=0,
    expected_anchor_sha256=None,
)
raise SystemExit("injected crash point was not reached")
"""

_RETRY_IN_FRESH_PROCESS = r"""
import json
import sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from imia.approval_policy_anchor import accept_policy_with_monotonic_anchor
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

anchor_path, state_path, snapshot_path, public_key_path = sys.argv[1:]
snapshot = json.loads(Path(snapshot_path).read_text(encoding="utf-8"))
public_key = Ed25519PublicKey.from_public_bytes(Path(public_key_path).read_bytes())
result = accept_policy_with_monotonic_anchor(
    anchor=SQLiteHostMonotonicAnchor(anchor_path),
    database=state_path,
    snapshot=snapshot,
    trusted_root_public_key=public_key,
    verification_time="2026-12-30T00:00:00Z",
    expected_anchor_sequence=0,
    expected_anchor_sha256=None,
)
if result["accepted"] is not True or result["local_state"].get("accepted") is not True:
    raise SystemExit("exact retry did not converge local policy state")
"""


def test_real_anchor_exact_retry_recovers_after_actual_process_exit(tmp_path: Path):
    root = Ed25519PrivateKey.generate()
    anchor_path = tmp_path / "external-anchor.sqlite3"
    state_path = tmp_path / "policy-state.sqlite3"
    snapshot_path = tmp_path / "signed-snapshot.json"
    public_key_path = tmp_path / "root-public-key.bin"
    snapshot = create_signed_approval_policy_snapshot(
        policy_id="approval-policy-main",
        sequence=1,
        issued_at="2026-12-01T00:00:00Z",
        expires_at="2027-12-31T00:00:00Z",
        active_receipt_key_id="receipt-active",
        allowed_receipt_key_ids=["receipt-active"],
        revoked_receipt_key_ids=[],
        root_private_key=root,
        previous_snapshot_sha256=None,
    )
    snapshot_path.write_text(json.dumps(snapshot), encoding="utf-8")
    public_key_path.write_bytes(
        root.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
    )
    args = [
        sys.executable,
        "-c",
        _CRASH_AFTER_ANCHOR_CAS,
        str(anchor_path),
        str(state_path),
        str(snapshot_path),
        str(public_key_path),
    ]
    crashed = subprocess.run(args, check=False, timeout=20)
    assert crashed.returncode == 73

    root_fingerprint = _root_fingerprint(root.public_key())
    target = {"sequence": 1, "snapshot_sha256": snapshot["snapshot_sha256"]}
    assert SQLiteHostMonotonicAnchor(anchor_path).read_head(
        root_fingerprint=root_fingerprint
    ) == target
    assert read_approval_policy_head(
        database=str(state_path), trusted_root_public_key=root.public_key()
    ) == {"sequence": 0, "snapshot_sha256": None, "updated_at": None}

    retried = subprocess.run(
        [
            sys.executable,
            "-c",
            _RETRY_IN_FRESH_PROCESS,
            str(anchor_path),
            str(state_path),
            str(snapshot_path),
            str(public_key_path),
        ],
        check=False,
        timeout=20,
    )
    assert retried.returncode == 0
    assert SQLiteHostMonotonicAnchor(anchor_path).read_head(
        root_fingerprint=root_fingerprint
    ) == target
    assert read_approval_policy_head(
        database=str(state_path), trusted_root_public_key=root.public_key()
    ) == {**target, "updated_at": "2026-12-30T00:00:00Z"}
