import hashlib

import pytest

from imia.millennium_artifact_store import (
    ingest_artifact_file,
    verify_stored_artifact,
)


def test_ingest_hashes_and_stores_exact_bytes(tmp_path):
    source = tmp_path / "paper.pdf"
    payload = b"mock research artifact bytes\x00\x01"
    source.write_bytes(payload)
    store = tmp_path / "artifact-store"

    manifest = ingest_artifact_file(
        source, store, artifact_id="paper-v1", kind="manuscript_pdf",
        source_url="https://example.org/paper.pdf", source_revision="git:abc123",
        media_type="application/pdf",
    )

    assert manifest["sha256"] == hashlib.sha256(payload).hexdigest()
    assert manifest["byte_count"] == len(payload)
    assert manifest["verification_scope"] == "BYTE_INTEGRITY_ONLY"
    assert manifest["mathematical_review_state"] == "NOT_ASSESSED"
    assert verify_stored_artifact(manifest, store_dir=store)["valid"] is True


def test_same_content_deduplicates_to_same_object(tmp_path):
    store = tmp_path / "store"
    manifests = []
    for name in ("one.pdf", "two.pdf"):
        source = tmp_path / name
        source.write_bytes(b"identical")
        manifests.append(ingest_artifact_file(
            source, store, artifact_id=name, kind="pdf",
            source_url="https://example.org/" + name, source_revision="commit:123",
            media_type="application/pdf",
        ))
    assert manifests[0]["storage_uri"] == manifests[1]["storage_uri"]
    assert manifests[0]["storage_path"] == manifests[1]["storage_path"]


@pytest.mark.parametrize("url", ["http://example.org/a.pdf", "file:///tmp/a.pdf", "not-a-url"])
def test_non_https_source_url_rejected(tmp_path, url):
    source = tmp_path / "a"
    source.write_bytes(b"x")
    with pytest.raises(ValueError):
        ingest_artifact_file(
            source, tmp_path / "store", artifact_id="a", kind="pdf",
            source_url=url, source_revision="commit:1", media_type="application/pdf",
        )


def test_missing_revision_rejected(tmp_path):
    source = tmp_path / "a"
    source.write_bytes(b"x")
    with pytest.raises(ValueError):
        ingest_artifact_file(
            source, tmp_path / "store", artifact_id="a", kind="pdf",
            source_url="https://example.org/a", source_revision="", media_type="application/pdf",
        )


def test_size_limit_enforced(tmp_path):
    source = tmp_path / "large"
    source.write_bytes(b"12345")
    with pytest.raises(ValueError, match="maximum allowed size"):
        ingest_artifact_file(
            source, tmp_path / "store", artifact_id="large", kind="pdf",
            source_url="https://example.org/a", source_revision="commit:1",
            media_type="application/pdf", max_bytes=4,
        )


def test_post_ingest_tampering_detected(tmp_path):
    source = tmp_path / "paper"
    source.write_bytes(b"original")
    store = tmp_path / "store"
    manifest = ingest_artifact_file(
        source, store, artifact_id="paper", kind="pdf",
        source_url="https://example.org/paper", source_revision="commit:1",
        media_type="application/pdf",
    )
    from pathlib import Path
    Path(manifest["storage_path"]).write_bytes(b"tampered")
    result = verify_stored_artifact(manifest, store_dir=store)
    assert result["valid"] is False
    assert result["expected_sha256"] != result["actual_sha256"]


def test_symlink_source_rejected(tmp_path):
    source = tmp_path / "actual"
    source.write_bytes(b"x")
    link = tmp_path / "link"
    link.symlink_to(source)
    with pytest.raises(ValueError, match="non-symlink"):
        ingest_artifact_file(
            link, tmp_path / "store", artifact_id="a", kind="pdf",
            source_url="https://example.org/a", source_revision="commit:1",
            media_type="application/pdf",
        )
