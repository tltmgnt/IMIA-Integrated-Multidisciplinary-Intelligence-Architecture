import pytest
from dataclasses import replace
from imia.evidence import EvidenceRecord
from imia.source_integrity import fingerprint, verify


def record():
    return EvidenceRecord("e1", "s1", "local:1", "measurement",
                          "2026-01-01T00:00:00Z", "manual")


def test_match_and_content_change():
    e = record()
    fp = fingerprint(e, b"abc")
    assert verify(e, b"abc", fp) == "match"
    assert verify(e, b"abd", fp) == "content_mismatch"
    assert verify(e, b"abcd", fp) == "content_mismatch"


def test_metadata_change():
    e = record()
    fp = fingerprint(e, b"abc")
    e.description = "changed"
    assert verify(e, b"abc", fp) == "metadata_mismatch"


def test_empty_and_invalid():
    e = record()
    fp = fingerprint(e, b"")
    assert verify(e, b"", fp) == "match"
    with pytest.raises(ValueError):
        verify(e, b"", replace(fp, content_sha256="bad"))
    with pytest.raises(TypeError):
        fingerprint(e, "not bytes")
    e.evidence_id = ""
    with pytest.raises(ValueError):
        fingerprint(e, b"")
