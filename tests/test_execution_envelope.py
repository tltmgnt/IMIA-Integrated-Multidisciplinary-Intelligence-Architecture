import json

import pytest

from imia.execution_envelope import (
    append_execution,
    create_execution_envelope,
    verify_execution_envelope,
    verify_ledger,
)


def envelope(**overrides):
    values = dict(
        cycle_id="cycle-test-001",
        campaign_id="riemann-hypothesis",
        run_id="run-001",
        source_commit="a" * 40,
        implementation_id="imia-probe-v1",
        code_digest="b" * 64,
        started_at="2026-12-23T10:00:00Z",
        completed_at="2026-12-23T10:00:01Z",
        status="COMPLETED",
        parameters={"bound": 100},
        inputs={"seed": 0},
        environment={"python": "3.12"},
        output={"value": 42},
        claim_ids=["claim-1"],
        evidence_refs=["evidence-1"],
    )
    values.update(overrides)
    return create_execution_envelope(**values)


def test_envelope_records_digests_and_claim_links():
    record = envelope()
    assert verify_execution_envelope(record) == []
    assert len(record["input_digest"]) == 64
    assert len(record["output_digest"]) == 64
    assert record["claim_ids"] == ["claim-1"]
    assert record["evidence_refs"] == ["evidence-1"]


def test_tampered_output_is_rejected():
    record = envelope()
    record["output"]["value"] = 43
    assert "output digest mismatch" in verify_execution_envelope(record)


def test_failure_and_timeout_are_preserved():
    failed = envelope(run_id="run-failed", status="FAILED", output=None,
                      error={"type": "RuntimeError", "message": "probe failed"})
    timed_out = envelope(run_id="run-timeout", status="TIMED_OUT", output=None,
                         error={"type": "Timeout", "message": "limit exceeded"})
    assert verify_execution_envelope(failed) == []
    assert verify_execution_envelope(timed_out) == []


def test_failure_without_error_is_rejected():
    with pytest.raises(ValueError, match="require an error"):
        envelope(status="FAILED", output=None)


def test_hash_chained_ledger_round_trip_and_duplicate_rejection(tmp_path):
    path = tmp_path / "evidence" / "executions.jsonl"
    first = envelope()
    second = envelope(run_id="run-002", replay_kind="SAME_RUNTIME",
                      replay_of="run-001")
    append_execution(path, first)
    append_execution(path, second)
    verified = verify_ledger(path)
    assert verified["valid"] is True
    assert verified["record_count"] == 2
    with pytest.raises(ValueError, match="duplicate run_id"):
        append_execution(path, first)


def test_ledger_detects_tampering(tmp_path):
    path = tmp_path / "executions.jsonl"
    append_execution(path, envelope())
    entry = json.loads(path.read_text())
    entry["record"]["output"]["value"] = 999
    path.write_text(json.dumps(entry) + "\n")
    verified = verify_ledger(path)
    assert verified["valid"] is False
    assert "entry digest mismatch" in verified["errors"][0]


def test_independent_replay_must_be_explicit():
    record = envelope(replay_kind="INDEPENDENT_IMPLEMENTATION",
                      replay_of="run-original")
    assert record["replay"]["kind"] == "INDEPENDENT_IMPLEMENTATION"
    assert record["replay"]["replay_of"] == "run-original"
