from __future__ import annotations

import threading

import pytest

from imia.w27_24_pinned_evidence_transport import AcquisitionInterrupted
from imia.w27_27_retry_host_controls import HostRequestGovernor


def test_semaphore_wait_polls_and_honors_cooperative_cancellation():
    governor = HostRequestGovernor(maximum_concurrent_per_host=1)
    release_held_slot = governor.acquire_slot("evidence.example.org")
    cancelled = threading.Event()
    observed = []

    def waiter():
        try:
            governor.acquire_slot(
                "evidence.example.org",
                control_check=lambda: "cancelled while queued" if cancelled.is_set() else None,
                wait_poll_seconds=0.01,
            )
        except AcquisitionInterrupted as exc:
            observed.append(str(exc))

    thread = threading.Thread(target=waiter)
    thread.start()
    cancelled.set()
    thread.join(timeout=1.0)
    release_held_slot()

    assert not thread.is_alive()
    assert observed == ["cancelled while queued"]


def test_callback_exception_after_slot_acquisition_does_not_leak_semaphore():
    governor = HostRequestGovernor(maximum_concurrent_per_host=1)

    def broken_check():
        raise RuntimeError("callback failed")

    with pytest.raises(RuntimeError, match="callback failed"):
        governor.acquire_slot("evidence.example.org", control_check=broken_check)

    release = governor.acquire_slot("evidence.example.org")
    release()


def test_rate_limit_wait_polls_cancellation_between_short_sleeps():
    now = [0.0]
    cancelled = [False]
    sleeps = []

    def sleep(seconds):
        sleeps.append(seconds)
        now[0] += seconds
        cancelled[0] = True

    governor = HostRequestGovernor(
        maximum_attempts_per_host=3,
        minimum_interval_seconds=1.0,
        monotonic=lambda: now[0],
        sleep=sleep,
    )
    governor.before_attempt("evidence.example.org")

    with pytest.raises(AcquisitionInterrupted, match="cancelled during rate wait"):
        governor.before_attempt(
            "evidence.example.org",
            control_check=lambda: "cancelled during rate wait" if cancelled[0] else None,
            wait_poll_seconds=0.05,
        )

    assert sleeps == [0.05]
    assert governor._counts["evidence.example.org"] == 2


def test_rate_limit_wait_checks_control_even_when_no_delay_remains():
    governor = HostRequestGovernor(monotonic=lambda: 10.0, sleep=lambda _: None)
    with pytest.raises(AcquisitionInterrupted, match="stop"):
        governor.before_attempt("evidence.example.org", control_check=lambda: "stop")
