#!/usr/bin/env python3
"""Execute pinned external verification commands and retain auditable evidence.

This is source replay only. It never issues independent-reproduction receipts.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "research/external-replay/manifest.v1.json"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != "imia.external-replay-manifest.v1":
        raise ValueError("unsupported manifest schema")
    seen: set[str] = set()
    for campaign in data.get("campaigns", []):
        cid, commit = campaign.get("id"), campaign.get("commit", "")
        if not cid or cid in seen:
            raise ValueError(f"missing or duplicate campaign id: {cid!r}")
        seen.add(cid)
        if len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
            raise ValueError(f"{cid}: commit must be a full lowercase SHA")
        if not campaign.get("repository", "").startswith("https://github.com/"):
            raise ValueError(f"{cid}: repository must be GitHub HTTPS")
        for command in campaign.get("commands", []):
            argv = command.get("argv")
            cwd = Path(command.get("cwd", "."))
            if not isinstance(argv, list) or not argv or not all(isinstance(x, str) for x in argv):
                raise ValueError(f"{cid}: invalid command argv")
            if cwd.is_absolute() or ".." in cwd.parts:
                raise ValueError(f"{cid}: unsafe working directory")
    return data


def logged(argv: list[str], cwd: Path, logs: Path, stem: str, timeout: int) -> dict[str, Any]:
    out, err = logs / f"{stem}.stdout.log", logs / f"{stem}.stderr.log"
    started = time.monotonic()
    rec: dict[str, Any] = {"argv": argv, "cwd": str(cwd), "started_at": now(), "timeout_seconds": timeout}
    try:
        with out.open("wb") as stdout, err.open("wb") as stderr:
            p = subprocess.run(argv, cwd=cwd, stdout=stdout, stderr=stderr,
                               timeout=timeout, check=False, env=os.environ.copy())
        rec["exit_code"] = p.returncode
        rec["status"] = "passed" if p.returncode == 0 else "failed"
    except subprocess.TimeoutExpired:
        rec.update(exit_code=None, status="timed_out")
    except FileNotFoundError as exc:
        err.write_text(f"executable unavailable: {exc}\n", encoding="utf-8")
        rec.update(exit_code=None, status="unavailable")
    except OSError as exc:
        err.write_text(f"execution error: {exc}\n", encoding="utf-8")
        rec.update(exit_code=None, status="failed")
    rec.update(finished_at=now(), duration_seconds=round(time.monotonic() - started, 3))
    rec["stdout_sha256"] = digest(out) if out.exists() else None
    rec["stderr_sha256"] = digest(err) if err.exists() else None
    rec["stdout_log"], rec["stderr_log"] = out.name, err.name
    return rec


def run_campaign(c: dict[str, Any], root: Path, timeout: int, git_timeout: int) -> dict[str, Any]:
    cid = c["id"]
    base = root / cid
    source, logs = base / "source", base / "logs"
    source.mkdir(parents=True)
    logs.mkdir(parents=True)
    r: dict[str, Any] = {
        "campaign_id": cid, "name": c["name"], "repository": c["repository"],
        "requested_commit": c["commit"], "status": "running", "commands": [],
        "result_boundary": "REPLAY_ONLY_NOT_INDEPENDENT_MATHEMATICAL_REPRODUCTION",
        "started_at": now()
    }
    git_steps = [
        ("init", ["git", "init", str(source)]),
        ("remote", ["git", "-C", str(source), "remote", "add", "origin", c["repository"]]),
        ("fetch", ["git", "-C", str(source), "fetch", "--no-tags", "--depth", "1", "origin", c["commit"]]),
        ("checkout", ["git", "-C", str(source), "checkout", "--detach", "FETCH_HEAD"])
    ]
    for i, (name, argv) in enumerate(git_steps):
        step = logged(argv, root, logs, f"git-{i:02d}-{name}", git_timeout)
        r[f"git_{name}"] = step
        if step["status"] != "passed":
            r.update(status="failed", failure_reason=f"git {name} failed", finished_at=now())
            return r
    head = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=False)
    r["checked_out_commit"] = head.stdout.strip() if head.returncode == 0 else None
    if r["checked_out_commit"] != c["commit"]:
        r.update(status="failed", failure_reason="checked-out SHA differs from manifest pin", finished_at=now())
        return r
    for i, command in enumerate(c["commands"], start=1):
        cwd = source / command.get("cwd", ".")
        if not cwd.is_dir():
            r["commands"].append({"name": command["name"], "status": "unavailable",
                                  "reason": f"missing cwd: {command.get('cwd', '.')}"})
            r.update(status="failed", failure_reason="command working directory missing")
            break
        item = logged(command["argv"], cwd, logs, f"command-{i:02d}", timeout)
        item["name"] = command["name"]
        r["commands"].append(item)
        if item["status"] != "passed":
            r.update(status="failed", failure_reason=f"{command['name']} ended {item['status']}")
            break
    else:
        r["status"] = "passed"
    r["notes"] = c.get("notes", "")
    dirty = subprocess.run(["git", "-C", str(source), "status", "--porcelain"],
                            capture_output=True, text=True, check=False)
    r["final_worktree_clean"] = dirty.returncode == 0 and not dirty.stdout.strip()
    r["finished_at"] = now()
    return r


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    ap.add_argument("--output-dir", type=Path, required=True)
    ap.add_argument("--campaign", action="append", dest="campaigns")
    ap.add_argument("--timeout-seconds", type=int, default=21600)
    ap.add_argument("--git-timeout-seconds", type=int, default=1800)
    args = ap.parse_args()
    if args.timeout_seconds <= 0 or args.git_timeout_seconds <= 0:
        ap.error("timeouts must be positive")
    manifest_path = args.manifest.resolve()
    data = load_manifest(manifest_path)
    wanted = set(args.campaigns or [])
    known = {c["id"] for c in data["campaigns"]}
    if wanted - known:
        ap.error("unknown campaign(s): " + ", ".join(sorted(wanted - known)))
    selected = [c for c in data["campaigns"] if not wanted or c["id"] in wanted]
    output = args.output_dir.resolve()
    if output.exists() and any(output.iterdir()):
        ap.error(f"output directory is not empty: {output}")
    output.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(manifest_path, output / "manifest.json")
    results = []
    for campaign in selected:
        result = run_campaign(campaign, output, args.timeout_seconds, args.git_timeout_seconds)
        results.append(result)
        (output / f"{campaign['id']}.result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"{campaign['id']}: {result['status']}", flush=True)
    aggregate = {
        "schema": "imia.external-replay-results.v1",
        "manifest_sha256": digest(output / "manifest.json"),
        "selected_campaigns": [c["id"] for c in selected],
        "campaign_results": results,
        "overall_status": "passed" if all(x["status"] == "passed" for x in results) else "incomplete_or_failed",
        "result_boundary": "REPLAY_ONLY_NOT_INDEPENDENT_MATHEMATICAL_REPRODUCTION",
        "targets_solved": [], "independent_reproductions_accepted": 0, "expert_reviews_accepted": 0
    }
    (output / "results.json").write_text(json.dumps(aggregate, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Results: {output / 'results.json'}", flush=True)
    return 0 if aggregate["overall_status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
