import sqlite3

import pytest

from imia.trust_roots import TrustRootRecord
from imia.trust_root_store import (
    DurableTrustRootStore,
    TrustRootStoreIntegrityError,
)


def root(version=1, **overrides):
    values = dict(
        trust_root_id="research-root",
        version=version,
        key_reference=f"kms://research/keys/root-{version}",
        algorithms=("Ed25519",),
        activated_at="2026-01-01T00:00:00Z",
    )
    values.update(overrides)
    return TrustRootRecord(**values)


def test_durable_store_survives_reopen_and_resolves_exact_version(tmp_path):
    database = tmp_path / "trust-roots.sqlite"
    store = DurableTrustRootStore(database)
    appended = store.register("production", root())
    assert appended["accepted"] is True

    reopened = DurableTrustRootStore(database)
    result = reopened.resolve(
        "production", "research-root", 1, "Ed25519",
        credential_issued_at="2026-02-01T00:00:00Z",
        verification_time="2026-03-01T00:00:00Z",
    )
    assert result["accepted"] is True
    assert result["key_reference"] == "kms://research/keys/root-1"
    assert reopened.verify("production")["event_count"] == 1


def test_store_enforces_append_only_consecutive_versions(tmp_path):
    store = DurableTrustRootStore(tmp_path / "trust.sqlite")
    store.register("production", root())
    store.register("production", root(version=2))
    with pytest.raises(ValueError, match="already registered"):
        store.register("production", root(version=2))
    with pytest.raises(ValueError, match="consecutively"):
        store.register("production", root(version=4))


def test_store_isolates_named_registries(tmp_path):
    store = DurableTrustRootStore(tmp_path / "trust.sqlite")
    store.register("alpha", root())
    assert store.verify("beta")["event_count"] == 0
    assert store.snapshot("alpha")["registry"]["records"][0]["trust_root_id"] == "research-root"


def test_tampered_event_payload_is_rejected(tmp_path):
    database = tmp_path / "trust.sqlite"
    store = DurableTrustRootStore(database)
    store.register("production", root())
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE trust_root_events SET event_json = replace(event_json, 'root-1', 'evil-1')"
        )
    with pytest.raises(TrustRootStoreIntegrityError, match="digest"):
        store.verify("production")


def test_deleted_suffix_is_detected_by_stored_head(tmp_path):
    database = tmp_path / "trust.sqlite"
    store = DurableTrustRootStore(database)
    store.register("production", root())
    store.register("production", root(version=2))
    with sqlite3.connect(database) as connection:
        connection.execute(
            "DELETE FROM trust_root_events WHERE store_id = ? AND sequence = 1",
            ("production",),
        )
    with pytest.raises(TrustRootStoreIntegrityError, match="sequence|head"):
        store.verify("production")


def test_snapshot_explicitly_requires_external_authentication(tmp_path):
    store = DurableTrustRootStore(tmp_path / "trust.sqlite")
    store.register("production", root())
    snapshot = store.snapshot("production")
    assert snapshot["external_anchor_required"] is True
    assert snapshot["external_signature"] is None
    result = store.verify("production")
    assert result["registry_authority_authenticated"] is False
    assert result["key_material_stored"] is False
