"""Adversarial tests for repository-confined evidence resolution."""
import hashlib

from imia.evidence_resolver import (
    EvidenceArtifactRef,
    check_contract_compatibility,
    resolve_evidence,
)


def ref(path, payload, evidence_id="ev-1"):
    return EvidenceArtifactRef(evidence_id, path, hashlib.sha256(payload).hexdigest())


def test_resolves_matching_artifact_and_reports_digest(tmp_path):
    payload = b"verified evidence\n"
    (tmp_path / "artifact.txt").write_bytes(payload)
    report = resolve_evidence(tmp_path, [ref("artifact.txt", payload)])
    assert report.complete
    assert report.counts["VERIFIED"] == 1
    assert report.results[0].size_bytes == len(payload)


def test_detects_digest_mismatch(tmp_path):
    (tmp_path / "artifact.txt").write_bytes(b"actual")
    report = resolve_evidence(tmp_path, [
        EvidenceArtifactRef("ev", "artifact.txt", hashlib.sha256(b"expected").hexdigest())
    ])
    assert report.results[0].status == "DIGEST_MISMATCH"


def test_rejects_traversal_absolute_and_backslash_paths(tmp_path):
    refs = [
        EvidenceArtifactRef("a", "../secret", "0" * 64),
        EvidenceArtifactRef("b", "/etc/passwd", "0" * 64),
        EvidenceArtifactRef("c", r"..\secret", "0" * 64),
    ]
    report = resolve_evidence(tmp_path, refs)
    assert all(item.status == "UNSAFE_PATH" for item in report.results)


def test_rejects_symlink_components(tmp_path):
    outside = tmp_path.parent / "outside-evidence"
    outside.write_bytes(b"secret")
    (tmp_path / "link").symlink_to(outside)
    report = resolve_evidence(tmp_path, [
        EvidenceArtifactRef("ev", "link", hashlib.sha256(b"secret").hexdigest())
    ])
    assert report.results[0].status == "UNSAFE_PATH"


def test_missing_and_size_limit_are_reported(tmp_path):
    (tmp_path / "large.bin").write_bytes(b"12345")
    report = resolve_evidence(tmp_path, [
        EvidenceArtifactRef("missing", "absent", "0" * 64),
        EvidenceArtifactRef("large", "large.bin", hashlib.sha256(b"12345").hexdigest()),
    ], max_bytes=4)
    assert [item.status for item in report.results] == ["MISSING", "TOO_LARGE"]


def test_rejects_invalid_digest_and_non_regular_file(tmp_path):
    (tmp_path / "folder").mkdir()
    report = resolve_evidence(tmp_path, [
        EvidenceArtifactRef("bad", "folder", "not-a-digest"),
        EvidenceArtifactRef("dir", "folder", "0" * 64),
    ])
    assert report.results[0].status == "INVALID_REFERENCE"
    assert report.results[1].status == "NOT_REGULAR_FILE"


def test_contract_compatibility_is_exact_and_non_migrating():
    registry = {"tga-omega": {"1.0", "1.1"}}
    assert check_contract_compatibility("tga-omega", "1.0", registry) == (True, "supported")
    assert check_contract_compatibility("tga-omega", "2.0", registry)[0] is False
    assert check_contract_compatibility("unknown", "1.0", registry)[0] is False


def test_invalid_limit_rejected(tmp_path):
    import pytest
    with pytest.raises(ValueError):
        resolve_evidence(tmp_path, [], max_bytes=-1)
