"""Reproduction-aware cross-campaign evidence synthesis."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .execution_envelope import verify_ledger


def build_reproduction_index(ledger_path: str | Path) -> dict[str, Any]:
    """Fail-closed index of persisted primary/reproduction execution pairs."""
    ledger = verify_ledger(ledger_path)
    if not ledger.get("valid"):
        return {
            "schema": "imia.reproduction-index.v1",
            "ledger_valid": False,
            "ledger_record_count": ledger.get("record_count", 0),
            "errors": list(ledger.get("errors", [])),
            "by_primary_run": {},
            "scientific_independence_established": False,
        }

    records = [entry["record"] for entry in ledger["records"]]
    primaries = {
        record["run_id"]
        for record in records
        if record.get("replay", {}).get("kind") == "NONE"
    }
    grouped = {run_id: [] for run_id in primaries}
    for record in records:
        replay = record.get("replay", {})
        parent = replay.get("replay_of")
        if replay.get("kind") != "NONE" and parent in grouped:
            grouped[parent].append(record)

    index = {}
    for primary_id in sorted(primaries):
        attempts = sorted(grouped[primary_id], key=lambda record: record["run_id"])
        completed = [record for record in attempts if record.get("status") == "COMPLETED"]
        matches = [
            record for record in completed
            if isinstance(record.get("output"), dict)
            and record["output"].get("comparison", {}).get("matches_primary") is True
        ]
        mismatches = [
            record for record in completed
            if isinstance(record.get("output"), dict)
            and record["output"].get("comparison", {}).get("matches_primary") is False
        ]
        failures = [record for record in attempts if record.get("status") != "COMPLETED"]

        if not attempts:
            state = "MISSING"
        elif (matches and (mismatches or failures)) or (mismatches and failures):
            state = "MIXED_OUTCOMES"
        elif mismatches:
            state = "OUTPUT_MISMATCH"
        elif failures:
            state = "FAILED"
        elif matches:
            state = "MATCHED_OUTPUT"
        else:
            state = "UNASSESSED"

        index[primary_id] = {
            "state": state,
            "attempt_count": len(attempts),
            "matched_count": len(matches),
            "mismatch_count": len(mismatches),
            "failed_count": len(failures),
            "reproduction_run_ids": [record["run_id"] for record in attempts],
            "reproduction_kinds": sorted({
                record["replay"]["kind"] for record in attempts
            }),
            "scientific_independence_established": False,
        }

    return {
        "schema": "imia.reproduction-index.v1",
        "ledger_valid": True,
        "ledger_record_count": ledger["record_count"],
        "errors": [],
        "by_primary_run": index,
        "scientific_independence_established": False,
    }


def assess_campaign_reproductions(
    campaign_run_ids: list[str] | tuple[str, ...],
    reproduction_index: dict[str, Any],
) -> dict[str, Any]:
    """Summarize reproduction coverage; never promote scientific claims."""
    if not reproduction_index.get("ledger_valid"):
        return {
            "state": "INVALID_LEDGER",
            "runs": [],
            "scientific_independence_established": False,
        }

    entries = reproduction_index.get("by_primary_run", {})
    runs = []
    for run_id in sorted(set(campaign_run_ids)):
        if run_id in entries:
            item = entries[run_id]
        else:
            # A run absent from the ledger is not the same as a known primary
            # run whose ledger record has no reproduction attempt.
            item = {
                "state": "NOT_IN_LEDGER",
                "attempt_count": 0,
                "matched_count": 0,
                "mismatch_count": 0,
                "failed_count": 0,
                "reproduction_run_ids": [],
                "reproduction_kinds": [],
                "scientific_independence_established": False,
            }
        runs.append({"run_id": run_id, **item})

    states = {run["state"] for run in runs}
    if not states or states <= {"MISSING", "NOT_IN_LEDGER"}:
        # No campaign run has a reproduction attempt; unindexed runs do not
        # make this partial coverage because there is no reproduced subset.
        state = "MISSING"
    elif states & {"OUTPUT_MISMATCH", "MIXED_OUTCOMES"}:
        state = "REVIEW_REQUIRED"
    elif "FAILED" in states:
        state = "REPRODUCTION_FAILED_OR_INCOMPLETE"
    elif states & {"NOT_IN_LEDGER", "MISSING"}:
        state = "PARTIAL"
    elif "UNASSESSED" in states:
        state = "REVIEW_REQUIRED"
    elif states == {"MATCHED_OUTPUT"}:
        state = "MATCHED_OUTPUT"
    else:
        state = "REVIEW_REQUIRED"

    return {
        "state": state,
        "runs": runs,
        "scientific_independence_established": False,
    }
