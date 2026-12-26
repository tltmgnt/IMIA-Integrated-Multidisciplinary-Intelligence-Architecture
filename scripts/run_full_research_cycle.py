#!/usr/bin/env python3
"""Run the IMIA six-track cycle followed by pinned external artifact replays.

A completed run is a research-workflow record, not a mathematical proof.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from imia.six_campaign_cycle import run_cycle, write_cycle
from run_external_replay import load_manifest, run_campaign

BOUNDARY = "ORCHESTRATED_RESEARCH_AND_SOURCE_REPLAY_NOT_INDEPENDENT_PROOF"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def atomic_write_json(path: Path, value: Any) -> None:
    """Atomically publish JSON so interruption never exposes a partial checkpoint."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f".{uuid.uuid4().hex}.tmp")
    payload = json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"
    try:
        with temporary.open("w", encoding="utf-8") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def read_campaign_checkpoints(checkpoint_dir: Path) -> list[dict[str, Any]]:
    """Load only complete, atomically published per-campaign checkpoint records."""
    records: list[dict[str, Any]] = []
    if not checkpoint_dir.is_dir():
        return records
    for path in sorted(checkpoint_dir.glob("campaign-*.json")):
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(value, dict) and isinstance(value.get("campaign_id"), str):
            records.append(value)
    return records


# Keep the existing progress publisher on the same durable atomic-write primitive.
write_json_atomic = atomic_write_json


def directory_sha256(path: Path) -> str:
    if not path.is_dir():
        return ""
    digest = hashlib.sha256()
    for item in sorted(p for p in path.rglob("*") if p.is_file()):
        digest.update(item.relative_to(path).as_posix().encode("utf-8") + bytes([0]))
        with item.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    return digest.hexdigest()


def toolchain_identity() -> dict[str, str]:
    lean_version = "unavailable"
    if shutil.which("lean"):
        try:
            lean = subprocess.run(["lean", "--version"], capture_output=True,
                                  text=True, check=False, timeout=15)
            lean_version = (lean.stdout or lean.stderr).strip() or f"exit:{lean.returncode}"
        except (OSError, subprocess.TimeoutExpired) as exc:
            lean_version = f"error:{type(exc).__name__}"
    return {
        "python": sys.version.split()[0],
        "platform": f"{platform.system()}-{platform.machine()}",
        "lean": lean_version,
        "orchestrator_sha256": sha256(Path(__file__).resolve()),
        "replay_runner_sha256": sha256(ROOT / "scripts" / "run_external_replay.py"),
    }


def execute_cycle(
    output_dir: Path,
    manifest_path: Path,
    campaign_ids: list[str] | None = None,
    command_timeout: int = 21600,
    git_timeout: int = 1800,
    researchos_assurance: bool = True,
    parallel_campaigns: int = 6,
    max_campaign_attempts: int = 1,
    resume_from: Path | None = None,
    resume_source_run_id: str | None = None,
) -> dict[str, Any]:
    """Execute both IMIA's six-track cycle and pinned source replay phase."""
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    if any(output_dir.iterdir()):
        raise ValueError(f"output directory is not empty: {output_dir}")
    if parallel_campaigns < 1 or parallel_campaigns > 6:
        raise ValueError("parallel_campaigns must be between 1 and 6")
    if max_campaign_attempts < 1 or max_campaign_attempts > 2:
        raise ValueError("max_campaign_attempts must be 1 or 2")
    manifest = load_manifest(manifest_path)
    known = {item["id"] for item in manifest["campaigns"]}
    selected_ids = set(campaign_ids or known)
    unknown = selected_ids - known
    if not selected_ids or unknown:
        raise ValueError("invalid campaign selection: " + ", ".join(sorted(unknown or selected_ids)))

    run_id = uuid.uuid4().hex
    started_at = datetime.now(timezone.utc).isoformat()
    imia_report = run_cycle()
    if researchos_assurance:
        try:
            from imia.researchos_assurance import assess_campaign
            imia_report["researchos_assessments"] = [
                assess_campaign(campaign) for campaign in imia_report["campaigns"]
            ]
            imia_report.pop("digest", None)
            imia_report["digest"] = canonical_digest(imia_report)
        except ImportError as exc:
            imia_report["researchos_assurance_status"] = "UNAVAILABLE"
            imia_report["researchos_assurance_error"] = str(exc)
    imia_directory = write_cycle(imia_report, output_dir / "imia-cycle")

    replay_root = output_dir / "external-replay"
    replay_root.mkdir()
    (replay_root / "manifest.json").write_bytes(manifest_path.read_bytes())
    selected_campaigns = [c for c in manifest["campaigns"] if c["id"] in selected_ids]
    current_toolchain = toolchain_identity()
    checkpoint_dir = replay_root / "checkpoints"
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    resume_records: dict[str, dict[str, Any]] = {}
    resume_compatible = False
    if resume_from is not None:
        prior_replay = resume_from.resolve() / "external-replay"
        prior_manifest = prior_replay / "manifest.json"
        prior_results = prior_replay / "results.json"
        prior_checkpoints = prior_replay / "checkpoints"
        if not prior_manifest.is_file():
            raise ValueError("resume artifact is missing external-replay/manifest.json")
        if sha256(prior_manifest) != sha256(replay_root / "manifest.json"):
            raise ValueError("resume artifact manifest differs from current campaign manifest")
        if prior_results.is_file():
            previous = json.loads(prior_results.read_text(encoding="utf-8"))
            prior_records = previous.get("campaign_results", [])
            prior_toolchain = previous.get("toolchain_identity")
        else:
            prior_records = read_campaign_checkpoints(prior_checkpoints)
            metadata_path = prior_checkpoints / "metadata.json"
            metadata = (json.loads(metadata_path.read_text(encoding="utf-8"))
                        if metadata_path.is_file() else {})
            prior_toolchain = metadata.get("toolchain_identity")
        resume_compatible = prior_toolchain == current_toolchain
        resume_records = {
            item.get("campaign_id"): item
            for item in prior_records
            if isinstance(item, dict) and isinstance(item.get("campaign_id"), str)
        }
        prior_attempts = prior_replay / "attempts"
        if prior_attempts.is_dir():
            shutil.copytree(prior_attempts, replay_root / "attempts", dirs_exist_ok=True)

    atomic_write_json(checkpoint_dir / "metadata.json", {
        "schema": "imia.campaign-checkpoints.v1",
        "manifest_sha256": sha256(replay_root / "manifest.json"),
        "toolchain_identity": current_toolchain,
        "selected_campaigns": [campaign["id"] for campaign in selected_campaigns],
        "resume_source_run_id": resume_source_run_id,
    })

    def persist_campaign_checkpoint(record: dict[str, Any]) -> None:
        campaign_id = record.get("campaign_id")
        if not isinstance(campaign_id, str) or campaign_id not in selected_ids:
            raise ValueError("campaign checkpoint has an unknown campaign_id")
        atomic_write_json(checkpoint_dir / f"campaign-{campaign_id}.json", record)

    def execute_campaign(campaign: dict[str, Any]) -> dict[str, Any]:
        campaign_started = time.monotonic()
        cid = campaign["id"]
        history: list[dict[str, Any]] = []
        previous = resume_records.get(cid, {})
        attempt_root_base = replay_root / "attempts" / cid
        prior_history = previous.get("attempt_history", [])
        if isinstance(prior_history, list):
            history.extend(prior_history)
        existing_attempts = [path for path in attempt_root_base.glob("attempt-*") if path.is_dir()] if attempt_root_base.is_dir() else []
        prior_count = max(int(previous.get("attempt_count", 0) or 0), len(history), len(existing_attempts))
        interrupted_attempt = previous.get("active_attempt")
        if previous.get("status") == "running" and isinstance(interrupted_attempt, int):
            known_attempts = {item.get("attempt") for item in history}
            if interrupted_attempt not in known_attempts:
                history.append({
                    "attempt": interrupted_attempt,
                    "status": "interrupted",
                    "directory": f"attempts/{cid}/attempt-{interrupted_attempt}",
                    "failure_reason": "prior workflow ended before this attempt completed",
                })
            prior_count = max(prior_count, interrupted_attempt)
        elif prior_count > len(history):
            known_attempts = {item.get("attempt") for item in history}
            for attempt_path in sorted(existing_attempts):
                try:
                    attempt_number = int(attempt_path.name.removeprefix("attempt-"))
                except ValueError:
                    continue
                if attempt_number not in known_attempts:
                    history.append({"attempt": attempt_number, "status": "interrupted_or_unrecorded",
                                    "directory": attempt_path.relative_to(replay_root).as_posix(),
                                    "failure_reason": "Attempt directory existed without a durable completion record"})
            history.sort(key=lambda item: int(item.get("attempt", 0)))
        campaign_hash = canonical_digest(campaign)
        evidence_hash = directory_sha256(attempt_root_base)
        can_reuse = (
            resume_compatible and previous.get("status") == "passed"
            and previous.get("campaign_identity_sha256") == campaign_hash
            and previous.get("evidence_sha256")
            and previous.get("evidence_sha256") == evidence_hash
        )
        if can_reuse:
            result = dict(previous)
            result["resumed"] = True
            result["resumed_from_run_id"] = resume_source_run_id
            result["orchestrator_duration_seconds"] = round(time.monotonic() - campaign_started, 3)
            persist_campaign_checkpoint(result)
            return result

        result: dict[str, Any] = {}
        for attempt in range(prior_count + 1, prior_count + max_campaign_attempts + 1):
            attempt_root = replay_root / "attempts" / cid / f"attempt-{attempt}"
            attempt_root.mkdir(parents=True, exist_ok=True)
            persist_campaign_checkpoint({
                "campaign_id": cid, "name": campaign["name"],
                "repository": campaign["repository"], "requested_commit": campaign["commit"],
                "status": "running", "active_attempt": attempt,
                "attempt_count": len(history), "attempt_history": history,
                "campaign_identity_sha256": campaign_hash,
                "evidence_sha256": directory_sha256(attempt_root_base),
                "resumed": False, "resumed_from_run_id": resume_source_run_id,
            })
            try:
                result = run_campaign(campaign, attempt_root, command_timeout, git_timeout)
            except Exception as exc:  # noqa: BLE001 - isolate campaign failures so sibling replays continue
                result = {
                    "campaign_id": cid, "name": campaign["name"],
                    "repository": campaign["repository"], "requested_commit": campaign["commit"],
                    "status": "failed",
                    "failure_reason": f"orchestrator exception: {type(exc).__name__}: {exc}",
                    "commands": [],
                    "result_boundary": "REPLAY_ONLY_NOT_INDEPENDENT_MATHEMATICAL_REPRODUCTION",
                }
            history.append({
                "attempt": attempt,
                "status": result.get("status", "failed"),
                "directory": str((attempt_root / cid).relative_to(replay_root)),
                "failure_reason": result.get("failure_reason"),
            })
            result["attempt_count"] = len(history)
            result["attempt_history"] = history
            result["campaign_identity_sha256"] = campaign_hash
            result["evidence_sha256"] = directory_sha256(attempt_root_base)
            result["resumed"] = False
            result["resumed_from_run_id"] = resume_source_run_id
            persist_campaign_checkpoint(result)
            if result.get("status") == "passed":
                break
        result["attempt_count"] = len(history)
        result["attempt_history"] = history
        result["campaign_identity_sha256"] = campaign_hash
        result["evidence_sha256"] = directory_sha256(attempt_root_base)
        result["resumed"] = False
        result["resumed_from_run_id"] = resume_source_run_id
        result["orchestrator_duration_seconds"] = round(time.monotonic() - campaign_started, 3)
        persist_campaign_checkpoint(result)
        return result

    # Publish durable per-campaign checkpoints as futures complete, not only at the end.
    worker_count = min(parallel_campaigns, len(selected_campaigns))
    replay_started = time.monotonic()
    progress_path = replay_root / "progress.json"
    progress = {
        "schema": "imia.campaign-progress.v1", "status": "running",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "selected_campaigns": [item["id"] for item in selected_campaigns],
        "completed_campaigns": [], "failed_campaigns": [],
        "running_campaigns": [], "pending_campaigns": [item["id"] for item in selected_campaigns],
        "parallelism": worker_count, "estimated_remaining_seconds": None,
        "estimate_method": "mean completed campaign duration times outstanding campaigns divided by worker count; indicative only",
    }
    write_json_atomic(progress_path, progress)
    completed_by_id: dict[str, dict[str, Any]] = {}
    future_campaigns: dict[Any, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=worker_count, thread_name_prefix="imia-replay") as pool:
        for campaign in selected_campaigns:
            future_campaigns[pool.submit(execute_campaign, campaign)] = campaign
        for future in as_completed(future_campaigns):
            campaign = future_campaigns[future]
            result = future.result()
            cid = campaign["id"]
            completed_by_id[cid] = result
            write_json_atomic(replay_root / f"{cid}.result.json", result)
            campaign_results = [completed_by_id[item["id"]] for item in selected_campaigns if item["id"] in completed_by_id]
            completed_ids = set(completed_by_id)
            outstanding = [item["id"] for item in selected_campaigns if item["id"] not in completed_ids]
            durations = [float(item.get("orchestrator_duration_seconds", 0.0)) for item in campaign_results]
            estimate = round((sum(durations) / len(durations)) * len(outstanding) / worker_count, 1) if durations and outstanding else 0.0
            progress.update({
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "completed_campaigns": [item["id"] for item in selected_campaigns if item["id"] in completed_ids],
                "failed_campaigns": [item["campaign_id"] for item in campaign_results if item.get("status") != "passed"],
                "running_campaigns": [future_campaigns[item]["id"] for item in future_campaigns if item not in completed_by_id and item.running()],
                "pending_campaigns": outstanding, "estimated_remaining_seconds": estimate,
            })
            write_json_atomic(progress_path, progress)
            partial = {
                "schema": "imia.external-replay-results.v1",
                "manifest_sha256": sha256(replay_root / "manifest.json"),
                "toolchain_identity": current_toolchain,
                "campaign_identity_sha256": canonical_digest(selected_campaigns),
                "resume_validation": "COMPATIBLE" if resume_from is not None and resume_compatible else "INCOMPATIBLE_TOOLCHAIN_NO_REUSE" if resume_from is not None else "NOT_REQUESTED",
                "resumed_from_run_id": resume_source_run_id,
                "resumed_campaigns": [item["campaign_id"] for item in campaign_results if item.get("resumed") is True],
                "selected_campaigns": [item["id"] for item in selected_campaigns],
                "parallelism": worker_count, "campaign_results": campaign_results,
                "completed_campaign_count": len(campaign_results), "overall_status": "in_progress",
                "result_boundary": "REPLAY_ONLY_NOT_INDEPENDENT_MATHEMATICAL_REPRODUCTION",
                "targets_solved": [], "independent_reproductions_accepted": 0, "expert_reviews_accepted": 0,
            }
            write_json_atomic(replay_root / "results.json", partial)
            summary_file = __import__("os").environ.get("GITHUB_STEP_SUMMARY")
            if summary_file:
                with Path(summary_file).open("a", encoding="utf-8") as summary:
                    summary.write(f"\n- Campaign `{cid}`: **{result.get('status', 'unknown')}**; {len(completed_ids)}/{len(selected_campaigns)} complete; indicative remaining {estimate:.1f}s.\n")
    campaign_results = [completed_by_id[item["id"]] for item in selected_campaigns]
    replay_wall_time = round(time.monotonic() - replay_started, 3)
    progress.update({"status": "completed", "finished_at": datetime.now(timezone.utc).isoformat(),
                     "completed_campaigns": [item["id"] for item in selected_campaigns],
                     "running_campaigns": [], "pending_campaigns": [],
                     "estimated_remaining_seconds": 0, "wall_time_seconds": replay_wall_time})
    write_json_atomic(progress_path, progress)

    replay_summary = {
        "schema": "imia.external-replay-results.v1",
        "manifest_sha256": sha256(replay_root / "manifest.json"),
        "toolchain_identity": current_toolchain,
        "campaign_identity_sha256": canonical_digest(selected_campaigns),
        "resume_validation": ("COMPATIBLE" if resume_from is not None and resume_compatible
                              else "INCOMPATIBLE_TOOLCHAIN_NO_REUSE" if resume_from is not None
                              else "NOT_REQUESTED"),
        "resumed_from_run_id": resume_source_run_id,
        "resumed_campaigns": [item["campaign_id"] for item in campaign_results
                              if item.get("resumed") is True],
        "selected_campaigns": [item["campaign_id"] for item in campaign_results],
        "parallelism": worker_count,
        "duration_seconds": round(sum(item.get("orchestrator_duration_seconds", 0.0) for item in campaign_results), 3),
        "wall_time_seconds": replay_wall_time,
        "campaign_results": campaign_results,
        "completed_campaign_count": len(campaign_results),
        "overall_status": "passed" if all(
            item["status"] == "passed" for item in campaign_results
        ) else "incomplete_or_failed",
        "result_boundary": "REPLAY_ONLY_NOT_INDEPENDENT_MATHEMATICAL_REPRODUCTION",
        "targets_solved": [],
        "independent_reproductions_accepted": 0,
        "expert_reviews_accepted": 0,
    }
    write_json_atomic(replay_root / "results.json", replay_summary)

    finished_at = datetime.now(timezone.utc).isoformat()
    result = {
        "schema": "imia.full-research-cycle-results.v1",
        "run_id": run_id,
        "started_at": started_at,
        "finished_at": finished_at,
        "status": "completed" if replay_summary["overall_status"] == "passed" else "completed_with_replay_failures",
        "execution_phases": [
            {"phase": "IMIA_SIX_TRACK_RESEARCH_CYCLE", "status": "completed",
             "directory": str(imia_directory.relative_to(output_dir)),
             "campaign_count": len(imia_report["campaigns"]),
             "solution_claim": False},
            {"phase": "PINNED_EXTERNAL_SOURCE_REPLAY",
             "status": replay_summary["overall_status"],
             "directory": "external-replay",
             "campaign_count": len(campaign_results),
             "parallel_workers": worker_count},
        ],
        "imia_cycle": {
            "run_id": imia_report["run_id"],
            "digest": imia_report["digest"],
            "counts": imia_report["counts"],
            "assurance": imia_report["assurance"],
            "solution_claim": False,
        },
        "external_replay": replay_summary,
        "cross_campaign_discovery": {
            "status": "PROPOSED_ONLY",
            "items": imia_report.get("cross_problem", []),
            "promotion": "REQUIRES_SEPARATE_EVIDENCE_AND_REVIEW",
        },
        "result_boundary": BOUNDARY,
        "mathematical_solution_claims": [],
        "independent_reproductions_accepted": 0,
        "formal_proofs_accepted": 0,
        "expert_reviews_accepted": 0,
        "next_cycle": {
            "status": "READY_FOR_RESEARCHER_REVIEW",
            "automatic_claim_promotion": False,
            "automatic_recursive_dispatch": False,
        },
    }
    result["digest"] = canonical_digest(result)
    (output_dir / "results.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "run_id": run_id,
        "status": result["status"],
        "results": str(output_dir / "results.json"),
        "replay_status": replay_summary["overall_status"],
        "solution_claim": False,
    }, indent=2))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--manifest", type=Path,
                        default=ROOT / "research/external-replay/manifest.v1.json")
    parser.add_argument("--campaign", action="append", dest="campaigns")
    parser.add_argument("--timeout-seconds", type=int, default=21600)
    parser.add_argument("--git-timeout-seconds", type=int, default=1800)
    parser.add_argument("--parallel-campaigns", type=int, default=6,
                        help="maximum concurrent external campaign replays (1-6)")
    parser.add_argument("--max-campaign-attempts", type=int, choices=(1, 2), default=2,
                        help="maximum additional attempts per campaign")
    parser.add_argument("--resume-from", type=Path,
                        help="prior artifact root containing external-replay/results.json")
    parser.add_argument("--resume-source-run-id")
    parser.add_argument("--skip-researchos-assurance", action="store_true")
    args = parser.parse_args()
    if args.timeout_seconds <= 0 or args.git_timeout_seconds <= 0:
        parser.error("timeouts must be positive")
    if not 1 <= args.parallel_campaigns <= 6:
        parser.error("--parallel-campaigns must be between 1 and 6")
    try:
        result = execute_cycle(
            args.out, args.manifest, args.campaigns, args.timeout_seconds,
            args.git_timeout_seconds, not args.skip_researchos_assurance,
            args.parallel_campaigns, args.max_campaign_attempts,
            args.resume_from, args.resume_source_run_id,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    return 0 if result["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
