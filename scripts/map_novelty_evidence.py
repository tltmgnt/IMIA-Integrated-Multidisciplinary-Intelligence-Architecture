#!/usr/bin/env python3
"""Map IMIA novelty-register references to repository files without promoting claims."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

HEADING = re.compile(r"^###\\s+(N-\\d{3})\\s+—\\s+(.+?)\\s*$", re.MULTILINE)
PR_REF = re.compile(r"\\bPR\\s+#(\\d+)\\b", re.IGNORECASE)
INLINE = re.compile(r"\x60([^\x60]+)\x60")
EVIDENCE = re.compile(r"^\\*\\*Evidence:\\*\\*\\s*(.*)$", re.MULTILINE)


def _resolve_under_root(root: Path, path: Path, label: str) -> Path:
    resolved_root = root.resolve()
    resolved = path.resolve() if path.is_absolute() else (resolved_root / path).resolve()
    try:
        resolved.relative_to(resolved_root)
    except ValueError as exc:
        raise ValueError(f"{label} must resolve inside repository root: {path}") from exc
    return resolved


def _candidate_paths(evidence: str) -> list[str]:
    values = []
    for token in INLINE.findall(evidence):
        value = token.strip().strip(".,;:")
        if value and "://" not in value and not value.startswith("#") and "/" in value:
            values.append(value)
    return list(dict.fromkeys(values))


def map_register(root: Path, register_path: Path) -> dict[str, Any]:
    root = root.resolve()
    register = _resolve_under_root(root, register_path, "register")
    text = register.read_text(encoding="utf-8")
    matches = list(HEADING.finditer(text))
    clusters = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        section = text[match.start():end]
        evidence_match = EVIDENCE.search(section)
        evidence = evidence_match.group(1).strip() if evidence_match else ""
        paths = _candidate_paths(evidence)
        existing, missing = [], []
        for item in paths:
            try:
                target = _resolve_under_root(root, Path(item), "evidence path")
            except ValueError:
                missing.append(item)
                continue
            (existing if target.is_file() else missing).append(item)
        prs = sorted({int(number) for number in PR_REF.findall(section)})
        disposition = (
            "NO_REPOSITORY_PATH_CITED" if not paths else
            "PARTIAL_PATH_COVERAGE" if existing and missing else
            "MISSING_PATHS" if missing else "CITED_PATHS_PRESENT"
        )
        clusters.append({
            "id": match.group(1), "title": match.group(2),
            "evidence_text": evidence, "cited_paths": paths,
            "existing_paths": existing, "missing_paths": missing,
            "referenced_pr_numbers": prs, "path_disposition": disposition,
            "implementation_status": "NOT_ASSESSED_BY_PATH_EXISTENCE",
            "ci_status": "NOT_QUERIED", "scientific_validity": "NOT_ASSESSED",
            "prior_art_novelty": "NOT_ASSESSED",
        })
    return {
        "schema_version": "1.0.0", "record_type": "imia_novelty_evidence_map",
        "register": str(register.relative_to(root)), "cluster_count": len(clusters),
        "clusters": clusters,
        "assurance_limits": [
            "Path existence does not prove implementation completeness or behavior.",
            "This local mapper does not query PR state, commits, CI, releases, or external evidence.",
            "Tests and CI are not interpreted as scientific proof.",
            "Prior-art novelty and patentability are not assessed.",
            "No claim status is promoted by this report.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--register", type=Path, default=Path("docs/IMIA_NOVELTY_REGISTER.md"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/novelty-evidence-map.json"))
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        register = _resolve_under_root(root, args.register, "register")
        output = _resolve_under_root(root, args.output, "output")
    except ValueError as exc:
        parser.error(str(exc))
    if not register.is_file():
        parser.error(f"register not found: {register}")
    report = map_register(root, register)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
    print(f"Mapped {report['cluster_count']} novelty clusters -> {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
