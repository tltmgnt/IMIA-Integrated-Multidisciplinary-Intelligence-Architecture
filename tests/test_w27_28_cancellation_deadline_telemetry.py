from __future__ import annotations

from imia.w27_28_cancellation_deadline_telemetry import acquire_evidence_batch_with_deadline


class FakeResponse:
    def __init__(self, body=b"payload", status=200):
        self.body, self.offset, self.status = body, 0, status
    def getheaders(self):
        return [("Content-Type", "text/plain"), ("Content-Length", str(len(self.body)))]
    def read(self, size):
        chunk = self.body[self.offset:self.offset + size]
        self.offset += len(chunk)
        return chunk


class FakeConnection:
    def __init__(self, response):
        self.response = response
    def request(self, *args, **kwargs): pass
    def getresponse(self): return self.response
    def close(self): pass


def request():
    return {"evidence_ref": "e1", "requested_url": "https://evidence.example.org/a?secret=x",
            "resolved_addresses": ["8.8.8.8"]}


def test_cancelled_before_network_is_atomic_and_has_no_attempts():
    calls = []
    result = acquire_evidence_batch_with_deadline(
        requests=[request()], allowed_hosts=["evidence.example.org"],
        connection_factory=lambda *args: calls.append(args), cancel_check=lambda: True,
    )
    assert not result["valid"] and calls == []
    assert result["acquisition_records"] == result["audit_summary"] == []
    assert result["retry_telemetry"]["cancelled"] is True
    assert result["retry_telemetry"]["per_host_attempt_counts"] == {}


def test_deadline_expires_before_network():
    calls = []
    result = acquire_evidence_batch_with_deadline(
        requests=[request()], allowed_hosts=["evidence.example.org"],
        connection_factory=lambda *args: calls.append(args),
        monotonic=lambda: 10.0, deadline_monotonic=10.0,
    )
    assert not result["valid"] and calls == []
    assert result["retry_telemetry"]["deadline_exceeded"] is True


def test_cancellation_during_stream_discards_entire_batch():
    reads = []
    def cancel():
        return len(reads) >= 1
    def factory(*args):
        response = FakeResponse(b"abcdefgh")
        original = response.read
        def read(size):
            reads.append(True)
            return original(2)
        response.read = read
        return FakeConnection(response)
    result = acquire_evidence_batch_with_deadline(
        requests=[request()], allowed_hosts=["evidence.example.org"],
        connection_factory=factory, cancel_check=cancel, chunk_bytes=2,
    )
    assert not result["valid"]
    assert result["acquisition_records"] == result["audit_summary"] == []
    assert result["retry_telemetry"]["cancelled"] is True


def test_cancellation_during_backoff_stops_retry_and_reports_metadata_only():
    cancelled = {"value": False}
    attempts = []
    def factory(*args):
        attempts.append(args)
        return FakeConnection(FakeResponse(status=503))
    def sleep(_):
        cancelled["value"] = True
    result = acquire_evidence_batch_with_deadline(
        requests=[request()], allowed_hosts=["evidence.example.org"],
        connection_factory=factory, cancel_check=lambda: cancelled["value"],
        sleep=sleep, initial_backoff_seconds=0.1, maximum_backoff_seconds=0.1,
    )
    assert not result["valid"] and len(attempts) == 1
    telemetry = result["retry_telemetry"]
    assert telemetry["cancelled"] is True
    assert telemetry["retryable_http_status_counts"] == {"503": 1}
    assert telemetry["per_host_attempt_counts"] == {"evidence.example.org": 1}
    assert telemetry["artifact_bytes_included"] is False
    assert telemetry["request_urls_or_headers_included"] is False


def test_cancellation_callback_exception_fails_closed():
    calls = []
    def broken_callback():
        raise RuntimeError("callback error")
    result = acquire_evidence_batch_with_deadline(
        requests=[request()], allowed_hosts=["evidence.example.org"],
        connection_factory=lambda *args: calls.append(args), cancel_check=broken_callback,
    )
    assert not result["valid"] and calls == []
    assert result["retry_telemetry"]["cancellation_check_failed"] is True
