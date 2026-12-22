import hashlib
import sqlite3
from datetime import datetime, timezone

import pytest

from imia.reproduction_engine import ReproductionEngine, ReproductionError


def output_digest(value):
    raw = __import__("json").dumps(value, sort_keys=True, separators=(",", ":"),
                                   allow_nan=False).encode()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def manifest(expected=None):
    result = {"experiment_id": "exp-001", "claim_id": "claim-001",
        "code_digest": "sha256:" + "1" * 64,
        "dataset_digest": "sha256:" + "2" * 64,
        "environment_digest": "sha256:" + "3" * 64}
    if expected is not None:
        result["expected_output_digest"] = expected
    return result


def test_matching_output_is_reproduced():
    output = {"answer": 42, "units": "m"}
    engine = ReproductionEngine()
    record = engine.execute(manifest(output_digest(output)), lambda _: output,
                            executor_id="runner-a")
    assert record["status"] == "REPRODUCED"
    assert record["output_digest"] == output_digest(output)


def test_mismatched_output_is_failed():
    record = ReproductionEngine().execute(manifest("sha256:" + "0" * 64),
        lambda _: {"answer": 0}, executor_id="runner-a")
    assert record["status"] == "FAILED"


def test_missing_expected_output_is_inconclusive():
    record = ReproductionEngine().execute(manifest(), lambda _: {"answer": 42},
                                           executor_id="runner-a")
    assert record["status"] == "INCONCLUSIVE"


def test_runner_exception_is_recorded_as_inconclusive():
    def broken(_):
        raise RuntimeError("runner unavailable")
    record = ReproductionEngine().execute(manifest("sha256:" + "0" * 64),
                                           broken, executor_id="runner-a")
    assert record["status"] == "INCONCLUSIVE"
    assert "runner unavailable" in record["error"]


def test_manifest_requires_all_source_digests():
    item = manifest()
    del item["dataset_digest"]
    with pytest.raises(ReproductionError):
        ReproductionEngine.validate_manifest(item)


def test_manifest_rejects_malformed_digest():
    item = manifest()
    item["code_digest"] = "latest"
    with pytest.raises(ReproductionError):
        ReproductionEngine.validate_manifest(item)


def test_manifest_rejects_non_json_values():
    item = manifest()
    item["metadata"] = object()
    with pytest.raises(ReproductionError):
        ReproductionEngine.validate_manifest(item)


def test_runner_must_return_json_object():
    record = ReproductionEngine().execute(manifest("sha256:" + "0" * 64),
        lambda _: ["not", "an", "object"], executor_id="runner-a")
    assert record["status"] == "INCONCLUSIVE"


def test_ledger_chain_verifies_across_runs():
    engine = ReproductionEngine()
    engine.execute(manifest(), lambda _: {"v": 1}, executor_id="runner-a")
    engine.execute(manifest(), lambda _: {"v": 2}, executor_id="runner-b")
    assert engine.verify_ledger()["valid"]
    assert engine.verify_ledger()["records_checked"] == 2


def test_ledger_is_append_only():
    engine = ReproductionEngine()
    record = engine.execute(manifest(), lambda _: {"v": 1}, executor_id="runner-a")
    with pytest.raises(sqlite3.IntegrityError):
        engine.db.execute("DELETE FROM reproduction_runs WHERE run_id=?", (record["run_id"],))


def test_run_can_be_retrieved():
    engine = ReproductionEngine()
    record = engine.execute(manifest(), lambda _: {"v": 1}, executor_id="runner-a")
    assert engine.get_run(record["run_id"])["record_hash"] == record["record_hash"]


def test_naive_timestamp_rejected():
    with pytest.raises(ReproductionError):
        ReproductionEngine().execute(manifest(), lambda _: {"v": 1},
            executor_id="runner-a", now=datetime(2026, 1, 1))


def test_empty_executor_rejected():
    with pytest.raises(ReproductionError):
        ReproductionEngine().execute(manifest(), lambda _: {"v": 1}, executor_id=" ")
