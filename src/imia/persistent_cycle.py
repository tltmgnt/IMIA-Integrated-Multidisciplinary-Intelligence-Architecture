"""Persistent execution adapter for the bounded six-campaign cycle.

Records executions and same-runtime replays in the M73 hash-chained ledger.
These records are provenance/integrity evidence, not independent reproduction
or proof of any Millennium problem.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import six_campaign_cycle
from .execution_envelope import (
    append_execution,
    create_execution_envelope,
    sha256_digest,
    verify_ledger,
)

IMPLEMENTATION_ID = "imia.six_campaign_cycle.probe.v1"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _code_digest() -> str:
    source = six_campaign_cycle.probe.__code__
    payload = {
        "module": six_campaign_cycle.probe.__module__,
        "name": six_campaign_cycle.probe.__qualname__,
        "bytecode": source.co_code.hex(),
        "constants": repr(source.co_consts),
    }
    return sha256_digest(payload)


def _envelope(
    *,
    cycle_id: str,
    campaign_id: str,
    run_id: str,
    source_commit: str,
    started_at: str,
    status: str,
    inputs: Any,
    output: Any = None,
    error: dict[str, Any] | None = None,
    replay_kind: str = "NONE",
    replay_of: str | None = None,
) -> dict[str, Any]:
    return create_execution_envelope(
        cycle_id=cycle_id,
        campaign_id=campaign_id,
        run_id=run_id,
        source_commit=source_commit,
        implementation_id=IMPLEMENTATION_ID,
        code_digest=_code_digest(),
        started_at=started_at,
        completed_at=_now(),
        status=status,
        parameters={},
        inputs=inputs,
        environment={
            "python": platform.python_version(),
            "implementation": platform.python_implementation(),
            "platform": platform.platform(),
        },
        output=output,
        error=error,
        replay_kind=replay_kind,
        replay_of=replay_of,
    )


def run_persistent_cycle(
    output_dir: str | Path = "research/cycles",
    *,
    source_commit: str | None = None,
) -> dict[str, Any]:
    """Run the six-campaign cycle and persist primary/replay execution records.

    On an orchestration exception, a FAILED cycle-level envelope is appended
    before the original exception is re-raised.
    """
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    ledger_path = destination / "execution-ledger.jsonl"
    commit = source_commit or os.environ.get("GITHUB_SHA") or "local-unpinned"
    cycle_id = uuid.uuid4().hex
    cycle_started = _now()

    try:
        report = six_campaign_cycle.run_cycle()
        cycle_id = report["run_id"]
    except Exception as exc:
        failure = _envelope(
            cycle_id=cycle_id,
            campaign_id="six-campaign-cycle",
            run_id=uuid.uuid4().hex,
            source_commit=commit,
            started_at=cycle_started,
            status="FAILED",
            inputs={"runner": "six_campaign_cycle.run_cycle"},
            error={"type": type(exc).__name__, "message": str(exc)},
        )
        append_execution(ledger_path, failure)
        raise

    root = six_campaign_cycle.write_cycle(report, destination)
    ledger_path = root / "execution-ledger.jsonl"
    campaign_records = []
    for campaign in report["campaigns"]:
        campaign_id = campaign["problem_id"]
        primary_id = uuid.uuid4().hex
        started = _now()
        primary = _envelope(
            cycle_id=cycle_id,
            campaign_id=campaign_id,
            run_id=primary_id,
            source_commit=commit,
            started_at=started,
            status="COMPLETED",
            inputs={"problem_id": campaign_id},
            output=campaign["probe"],
        )
        append_execution(ledger_path, primary)
        campaign_records.append(primary_id)

        replay_id = uuid.uuid4().hex
        replay_started = _now()
        try:
            replay_output = six_campaign_cycle.probe(campaign_id)
            replay = _envelope(
                cycle_id=cycle_id,
                campaign_id=campaign_id,
                run_id=replay_id,
                source_commit=commit,
                started_at=replay_started,
                status="COMPLETED",
                inputs={"problem_id": campaign_id},
                output={
                    "probe": replay_output,
                    "matches_primary": replay_output == campaign["probe"],
                },
                replay_kind="SAME_RUNTIME",
                replay_of=primary_id,
            )
        except Exception as exc:
            replay = _envelope(
                cycle_id=cycle_id,
                campaign_id=campaign_id,
                run_id=replay_id,
                source_commit=commit,
                started_at=replay_started,
                status="FAILED",
                inputs={"problem_id": campaign_id},
                error={"type": type(exc).__name__, "message": str(exc)},
                replay_kind="SAME_RUNTIME",
                replay_of=primary_id,
            )
        append_execution(ledger_path, replay)
        campaign_records.append(replay_id)

    ledger = verify_ledger(ledger_path)
    if not ledger["valid"]:
        raise RuntimeError("new execution ledger failed verification: " + "; ".join(ledger["errors"]))
    report["execution_ledger"] = {
        "path": ledger_path.name,
        "valid": ledger["valid"],
        "record_count": ledger["record_count"],
        "head_digest": ledger["head_digest"],
        "primary_and_replay_run_ids": campaign_records,
        "independent_reproduction": "NOT_RUN",
    }
    report.pop("digest", None)
    report["digest"] = six_campaign_cycle.digest(report)
    (root / "results.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.glob("*.json"))
    }
    manifest["execution-ledger.jsonl"] = hashlib.sha256(ledger_path.read_bytes()).hexdigest()
    (root / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="research/cycles")
    parser.add_argument("--source-commit")
    args = parser.parse_args()
    report = run_persistent_cycle(args.out, source_commit=args.source_commit)
    print(json.dumps({
        "run_id": report["run_id"],
        "execution_ledger": report["execution_ledger"],
        "assurance": report["assurance"],
        "solution_claim": report["solution_claim"],
    }, indent=2))


if __name__ == "__main__":
    main()
