from __future__ import annotations

import hashlib

from imia.w27_21_evidence_acquisition_policy import validate_evidence_acquisition


def _record(**overrides):
    content = b"evidence payload"
    values = {
        "evidence_ref": "evidence-1",
        "requested_url": "https://evidence.example.org/report.pdf",
        "final_url": "https://evidence.example.org/report.pdf",
        "http_status": 200,
        "redirect_count": 0,
        "tls_verified": True,
        "content_type": "application/pdf",
        "content_length": len(content),
        "content": content,
        "expected_sha256": hashlib.sha256(content).hexdigest(),
        "acquired_at": "2026-12-25T12:00:00Z",
    }
    values.update(overrides)
    return values


def test_accepts_allowlisted_https_receipt_and_returns_bytes():
    result = validate_evidence_acquisition(
        acquisition_records=[_record()], allowed_hosts=["evidence.example.org"]
    )
    assert result["valid"]
    assert result["accepted_artifacts"] == {"evidence-1": b"evidence payload"}
    assert result["network_access_performed"] is False
    assert result["source_authenticity_established"] is False


def test_rejects_non_allowlisted_host_and_http():
    for url in ("https://attacker.example/report.pdf", "http://evidence.example.org/report.pdf"):
        result = validate_evidence_acquisition(
            acquisition_records=[_record(requested_url=url, final_url=url)],
            allowed_hosts=["evidence.example.org"],
        )
        assert not result["valid"]


def test_rejects_redirects_even_when_final_host_is_allowlisted():
    result = validate_evidence_acquisition(
        acquisition_records=[_record(
            requested_url="https://evidence.example.org/a",
            final_url="https://evidence.example.org/b",
            redirect_count=1,
        )],
        allowed_hosts=["evidence.example.org"],
    )
    assert not result["valid"]
    assert "redirect" in result["rejected_records"][0]["reason"]


def test_rejects_bad_status_tls_content_type_and_port():
    mutations = (
        {"http_status": 206},
        {"tls_verified": False},
        {"content_type": "application/octet-stream"},
        {"requested_url": "https://evidence.example.org:8443/a", "final_url": "https://evidence.example.org:8443/a"},
        {"requested_url": "https://user:pass@evidence.example.org/a", "final_url": "https://user:pass@evidence.example.org/a"},
    )
    for mutation in mutations:
        result = validate_evidence_acquisition(
            acquisition_records=[_record(**mutation)],
            allowed_hosts=["evidence.example.org"],
        )
        assert not result["valid"]


def test_rejects_digest_length_and_size_mismatches():
    mutations = (
        {"content": b"tampered"},
        {"content_length": 999},
        {"content_length": True},
    )
    for mutation in mutations:
        result = validate_evidence_acquisition(
            acquisition_records=[_record(**mutation)],
            allowed_hosts=["evidence.example.org"],
        )
        assert not result["valid"]
    oversized = validate_evidence_acquisition(
        acquisition_records=[_record()], allowed_hosts=["evidence.example.org"],
        maximum_artifact_bytes=2,
    )
    assert not oversized["valid"]


def test_rejects_duplicate_references_and_invalid_policy():
    duplicate = validate_evidence_acquisition(
        acquisition_records=[_record(), _record()], allowed_hosts=["evidence.example.org"]
    )
    assert not duplicate["valid"]
    invalid_policy = validate_evidence_acquisition(
        acquisition_records=[_record()], allowed_hosts=["evidence.example.org"],
        maximum_artifact_bytes=True,
    )
    assert not invalid_policy["valid"]


def test_rejects_url_fragment_and_nonstandard_port():
    for url in (
        "https://evidence.example.org/a#section",
        "https://evidence.example.org:444/a",
    ):
        result = validate_evidence_acquisition(
            acquisition_records=[_record(requested_url=url, final_url=url)],
            allowed_hosts=["evidence.example.org"],
        )
        assert not result["valid"]



def test_any_rejected_record_withholds_all_accepted_bytes():
    result = validate_evidence_acquisition(
        acquisition_records=[_record(), _record(evidence_ref="evidence-2", http_status=500)],
        allowed_hosts=["evidence.example.org"],
    )
    assert not result["valid"]
    assert result["accepted_artifacts"] == {}
    assert result["accepted_artifact_count"] == 0


def test_empty_acquisition_batch_is_not_vacuously_accepted():
    result = validate_evidence_acquisition(
        acquisition_records=[], allowed_hosts=["evidence.example.org"]
    )
    assert not result["valid"]
    assert result["accepted_artifacts"] == {}
