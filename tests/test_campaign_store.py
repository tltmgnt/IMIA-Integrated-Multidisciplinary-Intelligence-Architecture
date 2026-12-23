import sqlite3

import pytest

from imia.campaign_store import (
    CampaignIntegrityError, CampaignStore, CampaignVersionConflict,
)


def snapshot(campaign_id="c-1", marker=1):
    return {"schema": "test.v1", "campaign_id": campaign_id,
            "events": [{"sequence": marker, "type": "TEST"}]}


def test_save_and_load_latest_snapshot(tmp_path):
    store = CampaignStore(tmp_path / "campaigns.sqlite3")
    saved = store.save(snapshot(), expected_version=0)
    loaded = store.load("c-1")
    assert saved.version == 1
    assert loaded.payload == snapshot()
    assert loaded.digest == saved.digest


def test_history_preserves_prior_snapshots(tmp_path):
    store = CampaignStore(tmp_path / "campaigns.sqlite3")
    store.save(snapshot(marker=1), expected_version=0)
    store.save(snapshot(marker=2), expected_version=1)
    history = store.history("c-1")
    assert [item.version for item in history] == [1, 2]
    assert history[0].payload["events"][0]["sequence"] == 1
    assert store.load("c-1", version=1).payload["events"][0]["sequence"] == 1


def test_optimistic_version_check_rejects_stale_writer(tmp_path):
    store = CampaignStore(tmp_path / "campaigns.sqlite3")
    store.save(snapshot(), expected_version=0)
    with pytest.raises(CampaignVersionConflict, match="current version is 1"):
        store.save(snapshot(marker=2), expected_version=0)


def test_save_without_expected_version_appends_next_revision(tmp_path):
    store = CampaignStore(tmp_path / "campaigns.sqlite3")
    assert store.save(snapshot()).version == 1
    assert store.save(snapshot(marker=2)).version == 2


def test_invalid_json_and_missing_campaign_id_are_rejected(tmp_path):
    store = CampaignStore(tmp_path / "campaigns.sqlite3")
    with pytest.raises(ValueError, match="campaign_id"):
        store.save({"events": []})
    with pytest.raises(ValueError, match="finite JSON"):
        store.save({"campaign_id": "bad", "value": float("nan")})


def test_missing_campaign_is_reported(tmp_path):
    store = CampaignStore(tmp_path / "campaigns.sqlite3")
    with pytest.raises(KeyError, match="not found"):
        store.load("missing")


def test_digest_mismatch_is_detected(tmp_path):
    path = tmp_path / "campaigns.sqlite3"
    store = CampaignStore(path)
    store.save(snapshot(), expected_version=0)
    with sqlite3.connect(path) as connection:
        connection.execute(
            "UPDATE campaign_snapshots SET payload_json = ? WHERE campaign_id = ?",
            ('{"campaign_id":"c-1","tampered":true}', "c-1"),
        )
    with pytest.raises(CampaignIntegrityError, match="digest mismatch"):
        store.load("c-1")


def test_campaign_listing_returns_latest_revision(tmp_path):
    store = CampaignStore(tmp_path / "campaigns.sqlite3")
    store.save(snapshot("a"), expected_version=0)
    store.save(snapshot("a", marker=2), expected_version=1)
    store.save(snapshot("b"), expected_version=0)
    listing = store.list_campaigns()
    assert [(x["campaign_id"], x["latest_version"]) for x in listing] == [("a", 2), ("b", 1)]


def test_memory_database_is_supported():
    store = CampaignStore(":memory:")
    saved = store.save(snapshot())
    assert store.load("c-1").version == saved.version



def test_expected_version_rejects_bool_negative_and_non_integer(tmp_path):
    store = CampaignStore(tmp_path / "campaigns.sqlite3")
    for invalid in (True, -1, 1.5, "1"):
        with pytest.raises(ValueError, match="non-negative integer"):
            store.save(snapshot(), expected_version=invalid)


def test_context_manager_closes_store_and_persists_file_database(tmp_path):
    path = tmp_path / "campaigns.sqlite3"
    with CampaignStore(path) as store:
        store.save(snapshot(), expected_version=0)
    reopened = CampaignStore(path)
    assert reopened.load("c-1").version == 1
    reopened.close()


def test_close_releases_in_memory_database_anchor():
    store = CampaignStore(":memory:")
    store.save(snapshot(), expected_version=0)
    store.close()
    assert store._anchor is None



def test_in_memory_stores_are_isolated_from_each_other():
    first = CampaignStore(":memory:")
    second = CampaignStore(":memory:")
    first.save(snapshot(), expected_version=0)
    with pytest.raises(KeyError, match="not found"):
        second.load("c-1")
    first.close()
    second.close()
