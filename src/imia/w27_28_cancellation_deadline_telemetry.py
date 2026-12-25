"""W27.28 cancellation/deadline propagation and metadata-only retry telemetry.

Cancellation checks occur between blocking transport operations. They do not
interrupt an in-progress socket connect/read; configure finite socket timeouts
or use a transport with explicit socket cancellation for hard interruption.
"""
from __future__ import annotations

import math
import time
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from imia.w27_24_pinned_evidence_transport import AcquisitionInterrupted
from imia.w27_27_retry_host_controls import HostRequestGovernor, acquire_evidence_batch_with_controls

SCHEMA = "imia.w27-28-cancellation-deadline-telemetry.v1"


class _ObservedConnection:
    def __init__(self, inner: Any, host: str, telemetry: dict[str, Any]):
        self._inner, self._host, self._telemetry = inner, host, telemetry

    def request(self, *args: Any, **kwargs: Any) -> Any:
        try:
            return self._inner.request(*args, **kwargs)
        except Exception as exc:
            self._record_exception(exc)
            raise

    def getresponse(self) -> Any:
        try:
            response = self._inner.getresponse()
            status = getattr(response, "status", None)
            if isinstance(status, int) and status in {429, 500, 502, 503, 504}:
                self._telemetry["retryable_http_status_counts"][str(status)] += 1
            return response
        except Exception as exc:
            self._record_exception(exc)
            raise

    def _record_exception(self, exc: Exception) -> None:
        name = type(exc).__name__
        if name in {"TimeoutError", "ConnectionResetError", "ConnectionAbortedError", "BrokenPipeError"}:
            self._telemetry["retryable_transport_error_counts"][name] += 1

    def close(self) -> None:
        self._inner.close()


def acquire_evidence_batch_with_deadline(
    *,
    requests: Sequence[Mapping[str, Any]],
    allowed_hosts: Sequence[str],
    connection_factory: Callable[[str, str, float], Any],
    cancel_check: Callable[[], bool] | None = None,
    deadline_monotonic: float | None = None,
    monotonic: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
    governor: HostRequestGovernor | None = None,
    **controls: Any,
) -> dict[str, Any]:
    """Acquire an atomic batch with cooperative cancellation and deadline checks.

    The deadline is an absolute value from the same monotonic clock supplied
    through `monotonic`. Telemetry contains host-level counters and timing only;
    it never includes response bodies, URL paths/queries, or request headers.
    """
    if cancel_check is not None and not callable(cancel_check):
        return _reject("cancel_check must be callable")
    if deadline_monotonic is not None and (
        isinstance(deadline_monotonic, bool)
        or not isinstance(deadline_monotonic, (int, float))
        or not math.isfinite(float(deadline_monotonic))
    ):
        return _reject("deadline_monotonic must be a finite monotonic timestamp")

    started = monotonic()
    telemetry: dict[str, Any] = {
        "per_host_attempt_counts": Counter(),
        "retryable_http_status_counts": Counter(),
        "retryable_transport_error_counts": Counter(),
        "backoff_seconds": 0.0,
        "cancelled": False,
        "deadline_exceeded": False,
        "cancellation_check_failed": False,
    }

    def check() -> str | None:
        if deadline_monotonic is not None and monotonic() >= float(deadline_monotonic):
            telemetry["deadline_exceeded"] = True
            return "deadline exceeded"
        if cancel_check is not None:
            try:
                if cancel_check():
                    telemetry["cancelled"] = True
                    return "cancelled"
            except Exception:
                telemetry["cancellation_check_failed"] = True
                return "cancellation callback failed"
        return None

    def controlled_sleep(seconds: float) -> None:
        remaining = max(0.0, float(seconds))
        while remaining > 0:
            reason = check()
            if reason:
                raise AcquisitionInterrupted(reason)
            interval = min(0.05, remaining)
            before = monotonic()
            sleep(interval)
            after = monotonic()
            telemetry["backoff_seconds"] += max(0.0, after - before)
            remaining -= interval
        reason = check()
        if reason:
            raise AcquisitionInterrupted(reason)

    def observed_factory(host: str, pin: str, timeout: float) -> _ObservedConnection:
        reason = check()
        if reason:
            raise AcquisitionInterrupted(reason)
        telemetry["per_host_attempt_counts"][host] += 1
        return _ObservedConnection(connection_factory(host, pin, timeout), host, telemetry)

    result = acquire_evidence_batch_with_controls(
        requests=requests,
        allowed_hosts=allowed_hosts,
        connection_factory=observed_factory,
        governor=governor,
        sleep=controlled_sleep,
        control_check=check,
        **controls,
    )
    result["retry_telemetry"] = {
        "schema": SCHEMA,
        "per_host_attempt_counts": dict(sorted(telemetry["per_host_attempt_counts"].items())),
        "retryable_http_status_counts": dict(sorted(telemetry["retryable_http_status_counts"].items())),
        "retryable_transport_error_counts": dict(sorted(telemetry["retryable_transport_error_counts"].items())),
        "backoff_seconds": round(float(telemetry["backoff_seconds"]), 9),
        "elapsed_seconds": round(max(0.0, monotonic() - started), 9),
        "cancelled": telemetry["cancelled"],
        "deadline_exceeded": telemetry["deadline_exceeded"],
        "cancellation_check_failed": telemetry["cancellation_check_failed"],
        "artifact_bytes_included": False,
        "request_urls_or_headers_included": False,
    }
    return result


def _reject(reason: str) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "valid": False,
        "accepted": False,
        "acquisition_records": [],
        "audit_summary": [],
        "rejected_requests": [{"index": "-1", "reason": reason}],
        "network_access_performed": False,
        "dns_lookup_performed": False,
        "retry_telemetry": {
            "schema": SCHEMA,
            "per_host_attempt_counts": {},
            "retryable_http_status_counts": {},
            "retryable_transport_error_counts": {},
            "backoff_seconds": 0.0,
            "elapsed_seconds": 0.0,
            "cancelled": False,
            "deadline_exceeded": False,
            "cancellation_check_failed": False,
            "artifact_bytes_included": False,
            "request_urls_or_headers_included": False,
        },
    }
