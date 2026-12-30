#!/usr/bin/env python3
"""Audit syntactic evidence coverage for IMIA novelty clusters; never infer claim validity."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from typing import Any

def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))

def audit(path_map: dict[str, Any], github: dict[str, Any] | None = None) -> dict[str, Any]:
    github_by_id = {c["id"]: c for c in (github or {}).get("clusters", [])}
    rows = []
    for item in path_map.get("clusters", []):
        cid = item["id"]
        gh = github_by_id.get(cid, {})
        prs = gh.get("pull_requests", [])
        flags = []
        if not item.get("cited_paths"): flags.append("NO_SOURCE_PATH_CITED")
        if item.get("missing_paths"): flags.append("CITED_SOURCE_PATH_MISSING")
        if not item.get("referenced_pr_numbers"): flags.append("NO_PR_REFERENCE")
        if item.get("referenced_pr_numbers") and not prs: flags.append("GITHUB_METADATA_NOT_PROVIDED")
        for pr in prs:
            if pr.get("metadata_state") != "AVAILABLE":
                flags.append("PR_METADATA_UNAVAILABLE")
                continue
            if not pr.get("head_sha"): flags.append("PR_HEAD_SHA_MISSING")
            hc = pr.get("head_checks") or {}
            if hc.get("state") == "PENDING": flags.append("HEAD_CHECKS_PENDING")
            elif hc.get("state") == "FAILURE": flags.append("HEAD_CHECKS_FAILED")
            elif hc.get("state") in ("UNAVAILABLE", "NO_CHECK_RUNS_REPORTED"): flags.append("HEAD_CHECKS_UNAVAILABLE")
            if pr.get("merged"):
                if not pr.get("merge_commit_sha"): flags.append("MERGE_SHA_MISSING")
                mc = pr.get("merge_checks") or {}
                if mc.get("state") == "PENDING": flags.append("MERGE_CHECKS_PENDING")
                elif mc.get("state") == "FAILURE": flags.append("MERGE_CHECKS_FAILED")
                elif mc.get("state") in ("UNAVAILABLE", "NO_CHECK_RUNS_REPORTED"): flags.append("MERGE_CHECKS_UNAVAILABLE")
        flags = list(dict.fromkeys(flags))
        rows.append({
            "id": cid,
            "title": item.get("title"),
            "cited_paths": item.get("cited_paths", []),
            "existing_paths": item.get("existing_paths", []),
            "missing_paths": item.get("missing_paths", []),
            "referenced_pr_numbers": item.get("referenced_pr_numbers", []),
            "github_pr_count": len(prs),
            "coverage_flags": flags,
            "coverage_state": "STRUCTURAL_GAPS" if flags else "STRUCTURALLY_MAPPED",
            "claim_to_source_semantics": "NOT_ASSESSED",
            "implementation_correctness": "NOT_ASSESSED",
            "scientific_validity": "NOT_ASSESSED",
            "prior_art_novelty": "NOT_ASSESSED",
        })
    counts = {}
    for row in rows:
        counts[row["coverage_state"]] = counts.get(row["coverage_state"], 0) + 1
    return {
        "schema_version": "1.0.0",
        "record_type": "imia_novelty_claim_coverage_audit",
        "cluster_count": len(rows),
        "coverage_counts": counts,
        "clusters": rows,
        "assurance_limits": [
            "This audit checks only whether register citations resolve to path and PR metadata records.",
            "A present path or passing CI check does not establish that the source implements the stated claim.",
            "A missing citation is an evidence gap, not proof that an implementation does not exist.",
            "No implementation, scientific-validity, prior-art, patentability, or novelty claim is promoted.",
            "Human review is required to confirm source-to-claim semantic correspondence and evidence sufficiency.",
        ],
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path-map", type=Path, required=True)
    parser.add_argument("--github-evidence", type=Path)
    parser.add_argument("--output", type=Path, default=Path("artifacts/novelty-claim-coverage.json"))
    args = parser.parse_args()
    report = audit(load(args.path_map), load(args.github_evidence) if args.github_evidence else None)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
    print(f"Audited {report['cluster_count']} novelty clusters -> {args.output}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
