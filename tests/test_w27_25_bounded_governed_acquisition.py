from __future__ import annotations

from imia import w27_25_bounded_governed_acquisition as governed


def req(ref="evidence-1"):
    return {
        "evidence_ref": ref,
        "requested_url": "https://evidence.example.org/a.txt",
        "resolved_addresses": ["8.8.8.8"],
    }


def fake_transport(*, requests, **kwargs):
    return {
        "valid": True,
        "network_access_performed": True,
        "aggregate_byte_count": 7,
        "audit_summary": [{"evidence_ref": requests[0]["evidence_ref"], "byte_count": 7}],
        "acquisition_records": [{
            "evidence_ref": requests[0]["evidence_ref"],
            "requested_url": requests[0]["requested_url"],
            "final_url": requests[0]["requested_url"],
            "http_status": 200,
            "redirect_count": 0,
            "tls_verified": True,
            "content_type": "text/plain",
            "content_length": 7,
            "content": b"payload",
            "expected_sha256": "239f59ed55e737c77147cf55ad0c1b030b6d7ee748a7426952f9b852d5a935e5",
            "acquired_at": "2026-12-25T00:00:00+00:00",
        }],
    }


def test_request_count_cap_rejects_before_transport(monkeypatch):
    called = []
    monkeypatch.setattr(governed, "acquire_evidence_batch", lambda **kwargs: called.append(kwargs))
    result = governed.acquire_and_verify_governed_evidence(
        requests=[req(), req("evidence-2")], witnesses=[], allowed_hosts=["evidence.example.org"],
        maximum_requests=1,
    )
    assert result["valid"] is False
    assert called == []


def test_aggregate_budget_passed_to_transport_and_verification_is_composed(monkeypatch):
    seen = {}
    def transport(**kwargs):
        seen.update(kwargs)
        return fake_transport(requests=kwargs["requests"])
    def verify(**kwargs):
        seen["verified_records"] = kwargs["acquisition_records"]
        return {"valid": True, "verified_artifact_count": 1}
    monkeypatch.setattr(governed, "acquire_evidence_batch", transport)
    monkeypatch.setattr(governed, "verify_governed_evidence_acquisition", verify)
    result = governed.acquire_and_verify_governed_evidence(
        requests=[req()], witnesses=[{"witness_id": "w1"}],
        allowed_hosts=["evidence.example.org"], maximum_batch_bytes=1234,
    )
    assert result["valid"] is True
    assert seen["maximum_batch_bytes"] == 1234
    assert seen["verified_records"][0]["content"] == b"payload"
    assert result["artifact_bytes_returned"] is False
    assert "acquisition_records" not in result
    assert "content" not in result["transport_audit_summary"][0]


def test_transport_rejection_never_calls_verifier(monkeypatch):
    monkeypatch.setattr(governed, "acquire_evidence_batch", lambda **kwargs: {
        "valid": False, "rejected_requests": [{"index": "0", "reason": "limit"}],
        "aggregate_byte_count": 0, "network_access_performed": True,
    })
    called = []
    monkeypatch.setattr(governed, "verify_governed_evidence_acquisition", lambda **kwargs: called.append(kwargs))
    result = governed.acquire_and_verify_governed_evidence(
        requests=[req()], witnesses=[], allowed_hosts=["evidence.example.org"],
    )
    assert result["valid"] is False
    assert called == []


def test_empty_and_oversized_request_batches_rejected_before_network(monkeypatch):
    called = []
    monkeypatch.setattr(governed, "acquire_evidence_batch", lambda **kwargs: called.append(kwargs))
    empty = governed.acquire_and_verify_governed_evidence(requests=[], witnesses=[], allowed_hosts=["evidence.example.org"])
    oversized = governed.acquire_and_verify_governed_evidence(
        requests=[req(), req("evidence-2")], witnesses=[], allowed_hosts=["evidence.example.org"], maximum_requests=1,
    )
    assert not empty["valid"] and not oversized["valid"]
    assert called == []
