"""Deterministic, non-certifying portfolio report for the six Millennium workspaces."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from .millennium import list_problems
from .millennium_dependency_audit import audit_millennium_workspace
from .millennium_workspace import validate_workspace

REPORT_SCHEMA = "imia.millennium-audit-report.v1"


def _canonical_digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_millennium_audit_report(directory: str | Path = "research/millennium") -> dict[str, Any]:
    """Build a stable portfolio snapshot; no workspace is modified.

    The report digest excludes timestamps by design. Each initialized workspace
    is additionally bound to the SHA-256 of its exact source bytes.
    """
    root = Path(directory)
    tracks: list[dict[str, Any]] = []
    for problem in list_problems():
        path = root / f"{problem.id}.json"
        base: dict[str, Any] = {
            "problem_id": problem.id,
            "title": problem.title,
            "field": problem.field,
            "target": problem.target,
            "starter_scaffold_obligations": len(problem.core_obligations),
            "solution_claim": False,
            "proof_complete": False,
            "claim_promoted": False,
        }
        if not path.is_file():
            tracks.append({
                **base,
                "workspace_status": "NOT_INITIALIZED",
                "workspace_sha256": None,
                "obligations_total": 0,
                "obligations_by_status": {},
                "evidence_links": 0,
                "formal_checks_by_status": {},
                "target_roots": [],
                "reachable_obligations": [],
                "disconnected_obligations": [],
                "unresolved_obligations": [],
                "declared_assumptions": [],
                "cycles": [],
                "audit_errors": [],
                "structurally_valid": False,
            })
            continue

        raw = path.read_bytes()
        base["workspace_sha256"] = hashlib.sha256(raw).hexdigest()
        try:
            workspace = json.loads(raw.decode("utf-8"))
            validation_errors = validate_workspace(workspace)
            if validation_errors:
                raise ValueError("; ".join(validation_errors))
            audit = audit_millennium_workspace(workspace)
            obligations = workspace["obligations"]
            statuses = sorted({item["status"] for item in obligations})
            formal_statuses = sorted({
                item.get("status", "UNKNOWN") for item in workspace.get("formal_checks", [])
            })
            tracks.append({
                **base,
                "workspace_status": "AUDITED",
                "obligations_total": len(obligations),
                "obligations_by_status": {
                    status: sum(item["status"] == status for item in obligations)
                    for status in statuses
                },
                "evidence_links": sum(len(item.get("evidence_ids", [])) for item in obligations),
                "formal_checks_by_status": {
                    status: sum(item.get("status", "UNKNOWN") == status
                                for item in workspace.get("formal_checks", []))
                    for status in formal_statuses
                },
                "target_roots": audit["target_roots"],
                "reachable_obligations": audit["reachable_obligations"],
                "disconnected_obligations": audit["disconnected_obligations"],
                "unresolved_obligations": audit["unresolved_obligations"],
                "declared_assumptions": audit["declared_assumptions"],
                "cycles": audit["cycles"],
                "audit_errors": audit["errors"],
                "structurally_valid": audit["structurally_valid"],
            })
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, KeyError, TypeError) as exc:
            tracks.append({
                **base,
                "workspace_status": "INVALID_WORKSPACE",
                "obligations_total": 0,
                "obligations_by_status": {},
                "evidence_links": 0,
                "formal_checks_by_status": {},
                "target_roots": [],
                "reachable_obligations": [],
                "disconnected_obligations": [],
                "unresolved_obligations": [],
                "declared_assumptions": [],
                "cycles": [],
                "audit_errors": [{"code": "WORKSPACE_INVALID", "detail": str(exc)}],
                "structurally_valid": False,
            })

    summary = {
        "tracks_total": len(tracks),
        "workspaces_audited": sum(t["workspace_status"] == "AUDITED" for t in tracks),
        "workspaces_not_initialized": sum(t["workspace_status"] == "NOT_INITIALIZED" for t in tracks),
        "workspaces_invalid": sum(t["workspace_status"] == "INVALID_WORKSPACE" for t in tracks),
        "structurally_valid_workspaces": sum(
            t["workspace_status"] == "AUDITED" and t["structurally_valid"] for t in tracks
        ),
        "obligations_total": sum(t["obligations_total"] for t in tracks),
        "evidence_links_total": sum(t["evidence_links"] for t in tracks),
        "formal_checks_total": sum(sum(t["formal_checks_by_status"].values()) for t in tracks),
        "proofs_complete": 0,
        "solutions_claimed": 0,
    }
    report: dict[str, Any] = {
        "schema": REPORT_SCHEMA,
        "summary": summary,
        "tracks": tracks,
        "interpretation": [
            "This report measures workspace initialization and researcher-authored structural metadata only.",
            "Starter scaffold obligations are not an exhaustive proof decomposition.",
            "Target-root mappings must be supplied explicitly by a researcher.",
            "Formal-check counts do not establish semantic correspondence or a complete proof.",
            "No track is represented as solved, proof-complete, or prize-eligible.",
        ],
        "governance": {
            "solution_claim": False,
            "proof_complete": False,
            "claim_promoted": False,
            "proof_registry_mutated": False,
        },
    }
    report["report_sha256"] = _canonical_digest(report)
    return report


def render_markdown(report: dict[str, Any]) -> str:
    """Render a concise deterministic Markdown view of a generated report."""
    summary = report["summary"]
    lines = [
        "# Millennium Six-Problem Workspace Audit",
        "",
        f"Report SHA-256: `{report['report_sha256']}`",
        "",
        "## Portfolio summary",
        "",
        f"- Tracks: {summary['tracks_total']}",
        f"- Workspaces audited: {summary['workspaces_audited']}",
        f"- Not initialized: {summary['workspaces_not_initialized']}",
        f"- Invalid workspaces: {summary['workspaces_invalid']}",
        f"- Structurally valid workspaces: {summary['structurally_valid_workspaces']}",
        f"- Research obligations recorded: {summary['obligations_total']}",
        f"- Evidence links: {summary['evidence_links_total']}",
        f"- Formal-check records: {summary['formal_checks_total']}",
        "- Complete proofs: 0 (not established by this audit)",
        "- Solutions claimed: 0",
        "",
        "## Per-problem status",
        "",
        "| Problem | Workspace | Obligations | Target roots | Reachable | Unresolved | Structurally valid |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for track in report["tracks"]:
        lines.append(
            f"| {track['title']} | {track['workspace_status']} | "
            f"{track['obligations_total']} | {len(track['target_roots'])} | "
            f"{len(track['reachable_obligations'])} | "
            f"{len(track['unresolved_obligations'])} | "
            f"{'yes' if track['structurally_valid'] else 'no'} |"
        )
    lines.extend(["", "## Interpretation and limitations", ""])
    lines.extend(f"- {item}" for item in report["interpretation"])
    lines.extend([
        "",
        "This is a reproducible workspace/metadata audit, not a mathematical proof or a claim that any Millennium problem has been solved.",
        "",
    ])
    return "\n".join(lines)


def write_reports(
    directory: str | Path = "research/millennium",
    *,
    json_out: str | Path = "artifacts/millennium-audit.json",
    markdown_out: str | Path = "artifacts/millennium-audit.md",
) -> dict[str, Any]:
    report = build_millennium_audit_report(directory)
    json_path, markdown_path = Path(json_out), Path(markdown_out)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown_path.write_text(render_markdown(report), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", default="research/millennium")
    parser.add_argument("--json-out", default="artifacts/millennium-audit.json")
    parser.add_argument("--markdown-out", default="artifacts/millennium-audit.md")
    args = parser.parse_args()
    report = write_reports(args.directory, json_out=args.json_out, markdown_out=args.markdown_out)
    print(json.dumps({
        "report_sha256": report["report_sha256"],
        "summary": report["summary"],
        "json": args.json_out,
        "markdown": args.markdown_out,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
