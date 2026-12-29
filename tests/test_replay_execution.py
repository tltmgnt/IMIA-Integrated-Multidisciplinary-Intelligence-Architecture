import hashlib
import sys

import pytest

from imia.replay_execution import execute_reproduction, record_replay_result
from imia.research_event_store import ResearchEventStore

COMMIT = "a" * 40


def run(command, **kwargs):
    options = {
        "run_id": "run-1",
        "command": command,
        "input_bytes": b"fixture-input",
        "source_commit": COMMIT,
        "implementation_id": "impl-independent",
        "operator_id": "operator-independent",
        "environment_id": "env-independent",
    }
    options.update(kwargs)
    return execute_reproduction(**options)


def test_successful_execution_pins_input_and_output():
    expected = hashlib.sha256(b"fixture-input").hexdigest()
    result = run([sys.executable, "-c", "import pathlib,sys; sys.stdout.buffer.write(pathlib.Path('input.bin').read_bytes())"],
                 expected_output_digest=expected)
    assert result.status == "COMPLETED"
    assert result.input_digest == expected
    assert result.output_digest == expected
    assert result.output_matches_expected is True
    assert result.stdout == b"fixture-input"


def test_nonzero_exit_is_retained():
    result = run([sys.executable, "-c", "import sys; print('diagnostic', file=sys.stderr); sys.exit(7)"])
    assert result.status == "EXIT_NONZERO"
    assert result.exit_code == 7
    assert b"diagnostic" in result.stderr


def test_timeout_kills_child():
    result = run([sys.executable, "-c", "import time; time.sleep(5)"], timeout_seconds=0.1)
    assert result.status == "TIMEOUT"
    assert result.timed_out is True


def test_output_mismatch_is_not_success():
    result = run([sys.executable, "-c", "print('different')"],
                 expected_output_digest=hashlib.sha256(b"expected").hexdigest())
    assert result.status == "OUTPUT_MISMATCH"
    assert result.output_matches_expected is False


def test_output_limit_is_reported(tmp_path):
    # On POSIX the file-size resource limit stops an oversized writer. On other
    # platforms, the post-run size check still reports the oversized artifact.
    result = run([sys.executable, "-c", "import sys; sys.stdout.write('x' * 4096)"],
                 max_output_bytes=128)
    assert result.status == "OUTPUT_LIMIT_EXCEEDED"
    assert result.output_limit_exceeded is True


def test_output_exactly_at_cap_is_conservatively_classified():
    result = run(
        [sys.executable, "-c", "import sys; sys.stdout.write('x' * 128)"],
        max_output_bytes=128,
    )
    assert result.output_bytes == 128
    assert result.status == "OUTPUT_LIMIT_EXCEEDED"


def test_unsafe_filename_and_invalid_provenance_rejected():
    with pytest.raises(ValueError, match="simple relative filename"):
        run([sys.executable, "-c", "pass"], input_filename="../escape")
    with pytest.raises(ValueError, match="must differ"):
        execute_reproduction(
            run_id="x", command=[sys.executable, "-c", "pass"], input_bytes=b"x",
            source_commit=COMMIT, implementation_id="same", operator_id="same",
            environment_id="different",
        )


def test_receipt_is_append_only_and_idempotent(tmp_path):
    result = run([sys.executable, "-c", "print('ok')"])
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    first = record_replay_result(store, "session", result)
    second = record_replay_result(store, "session", result)
    assert first == second
    assert first["payload"]["claim_state_transition"] == "NONE"
    assert first["payload"]["evidence_promotion"] == "NOT_AUTHORIZED"
    assert store.verify("session")["event_count"] == 1


def test_conflicting_receipt_for_same_run_fails_closed(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    first = run([sys.executable, "-c", "print('first')"])
    second = run([sys.executable, "-c", "print('second')"])
    record_replay_result(store, "session", first)
    with pytest.raises(ValueError, match="different replay receipt"):
        record_replay_result(store, "session", second)


def test_reexecuted_identical_run_id_has_idempotent_receipt(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    command = [sys.executable, "-c", "print('stable')"]
    first = run(command)
    second = run(command)
    first_event = record_replay_result(store, "retry-session", first)
    second_event = record_replay_result(store, "retry-session", second)
    assert first_event == second_event
    assert store.verify("retry-session")["event_count"] == 1


def test_invalid_source_revision_rejected():
    with pytest.raises(ValueError, match="commit SHA"):
        run([sys.executable, "-c", "pass"], source_commit="main")
