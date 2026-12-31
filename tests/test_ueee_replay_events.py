import hashlib

import pytest

from imia.replay_execution import ResearchEventStore
from imia.ueee_replay_events import ReplayEvidenceError, evaluate_replay_pair


CONTEXT = {
    "experiment_id": "exp-090",
    "source_component": "test",
    "source_commit": "a" * 40,
}


def _record(*, output=b'{"x":1}', run_id="run", implementation="b", operator="op",
            environment="env", status="COMPLETED", input_bytes=b"input"):
    return {
        "run_id": run_id, "source_commit": "a" * 40,
        "input_digest": hashlib.sha256(input_bytes).hexdigest(),
        "output_bytes": output, "implementation_digest": implementation * 64,
        "operator_id": operator, "environment_fingerprint": environment * 64,
        "status": status,
    }


def _evaluate(tmp_path, primary=None, replay=None, policy="EXACT_BYTES_V1", **kwargs):
    return evaluate_replay_pair(
        context=CONTEXT, primary=primary or _record(),
        replay=replay or _record(run_id="replay"), comparison_policy=policy,
        artifact_store_dir=tmp_path / "objects", **kwargs,
    )


def test_e090_exact_same_inputs_and_outputs_is_replay_only(tmp_path):
    result = _evaluate(tmp_path)
    assert result["replay_outputs_match"] is True
    assert result["events"][0]["event_id"] == "E090"
    assert result["independent_reproduction_verified"] is False
    assert result["evidence_promotion"] == "NOT_AUTHORIZED"


def test_e090_declared_canonical_json_policy_is_versioned_and_explicit(tmp_path):
    result = _evaluate(
        tmp_path, primary=_record(output=b'{"x":1,"y":2}'),
        replay=_record(output=b'{ "y": 2, "x": 1 }', run_id="r"),
        policy="CANONICAL_JSON_V1",
    )
    assert result["replay_outputs_match"] is True
    assert result["events"][0]["details"]["comparison_policy"] == "CANONICAL_JSON_V1"


def test_e091_preserves_both_raw_outputs_in_content_addressed_store(tmp_path):
    result = _evaluate(
        tmp_path, primary=_record(output=b"primary"),
        replay=_record(output=b"replay", run_id="r"),
    )
    event = next(item for item in result["events"] if item["event_id"] == "E091")
    assert event["details"]["dependent_promotion_quarantined"] is True
    assert event["details"]["primary_artifact"]["sha256"] == hashlib.sha256(b"primary").hexdigest()
    assert event["details"]["replay_artifact"]["sha256"] == hashlib.sha256(b"replay").hexdigest()


def test_e092_e093_e094_are_independent_dimensions(tmp_path):
    primary = _record()
    replay = _record(run_id="r", operator="different", implementation="c", environment="z")
    result = _evaluate(tmp_path, primary=primary, replay=replay)
    ids = {event["event_id"] for event in result["events"]}
    assert "E092" not in ids
    assert "E093" not in ids
    assert "E094" not in ids


def test_same_operator_implementation_environment_each_reported(tmp_path):
    result = _evaluate(tmp_path)
    ids = {event["event_id"] for event in result["events"]}
    assert {"E092", "E093", "E094"} <= ids


def test_e095_partial_output_is_not_reproduced(tmp_path):
    result = _evaluate(tmp_path, replay=_record(run_id="r", status="TIMEOUT", output=b"partial"))
    assert any(event["event_id"] == "E095" for event in result["events"])
    assert result["replay_outputs_match"] is False


def test_changed_inputs_do_not_count_as_reproduction(tmp_path):
    result = _evaluate(tmp_path, replay=_record(run_id="r", input_bytes=b"changed"))
    assert not any(event["event_id"] == "E090" for event in result["events"])
    assert any(event["event_id"] == "E095" for event in result["events"])


def test_unknown_policy_fails_closed(tmp_path):
    with pytest.raises(ReplayEvidenceError):
        _evaluate(tmp_path, policy="NORMALIZE_WHATEVER")


def test_events_append_to_existing_research_event_store(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    _evaluate(tmp_path, event_store=store, session_id="s")
    assert [item["event_type"] for item in store.read_events("s")] == [
        "UEEE_E090", "UEEE_E092", "UEEE_E093", "UEEE_E094",
    ]
