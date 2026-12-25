from __future__ import annotations

import socket

from imia.w27_31_host_circuit_breaker import (
    HostCircuitBreaker,
    acquire_evidence_batch_with_circuit_breaker,
)


class _Clock:
    def __init__(self):
        self.now = 300.0

    def __call__(self):
        return self.now


def test_wrapper_retryable_factory_error_reopens_half_open_circuit():
    host = "evidence.example.org"
    clock = _Clock()
    breaker = HostCircuitBreaker(
        failure_threshold=1,
        reset_timeout_seconds=11,
        monotonic=clock,
    )
    breaker.record_failure(host, generation=0)
    clock.now += 11
    calls = []

    def failing_factory(requested_host, pin, timeout):
        calls.append("retryable")
        raise socket.timeout("deterministic connection establishment timeout")

    result = acquire_evidence_batch_with_circuit_breaker(
        requests=[{
            "evidence_ref": "paper-1",
            "requested_url": f"https://{host}/paper.txt",
            "resolved_addresses": ["8.8.8.8"],
        }],
        allowed_hosts=[host],
        connection_factory=failing_factory,
        circuit_breaker=breaker,
        maximum_attempts=3,
        sleep=lambda _: None,
    )

    assert result["valid"] is False
    state = result["circuit_breaker"]["hosts"][host]
    assert state["state"] == "OPEN"
    assert state["cooldown_remaining_seconds"] == 11
    assert calls == ["retryable"]
