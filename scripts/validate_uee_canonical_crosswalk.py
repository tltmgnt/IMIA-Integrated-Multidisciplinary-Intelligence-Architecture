#!/usr/bin/env python3
"""Validate the 140-scenario to 160-event candidate crosswalk.

Lexical candidates are discovery hints only; they are never semantic approval
or event coverage evidence.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MATRIX_PATH = ROOT / "docs/UEE_EVENTUALITY_MATRIX_V1.json"
CATALOG_PATH = ROOT / "research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json"
CROSSWALK_PATH = ROOT / "research/p-vs-np/eventuality/UEE_CANONICAL_CROSSWALK.json"


def git_blob_sha(content: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(content)).encode() + b"\\0" + content).hexdigest()


def validate(matrix: dict, catalog: dict, crosswalk: dict) -> list[str]:
    errors: list[str] = []
    scenarios = matrix.get("scenarios", [])
    events = catalog.get("events", [])
    rows = crosswalk.get("rows", [])
    scenario_ids = [x.get("id") for x in scenarios]
    event_ids = {x.get("event_id") for x in events}
    row_ids = [x.get("scenario_id") for x in rows]
    if len(scenarios) != 140 or len(set(scenario_ids)) != 140:
        errors.append("operational matrix must contain 140 unique scenarios")
    if len(events) != 160 or len(event_ids) != 160:
        errors.append("canonical catalog must contain 160 unique events")
    if row_ids != scenario_ids or len(set(row_ids)) != 140:
        errors.append("crosswalk rows must cover each scenario exactly once and in source order")
    candidate_count = approved_count = 0
    for row in rows:
        sid = row.get("scenario_id", "<missing>")
        candidates = row.get("candidate_event_links", [])
        approved = row.get("approved_event_links", [])
        candidate_ids = [x.get("event_id") for x in candidates]
        approved_ids = [x.get("event_id") for x in approved]
        candidate_count += len(candidates)
        approved_count += len(approved)
        if len(candidate_ids) != len(set(candidate_ids)):
            errors.append(f"{sid}: duplicate candidate event link")
        if len(approved_ids) != len(set(approved_ids)):
            errors.append(f"{sid}: duplicate approved event link")
        for event_id in candidate_ids + approved_ids:
            if event_id not in event_ids:
                errors.append(f"{sid}: unknown canonical event {event_id}")
        for candidate in candidates:
            if candidate.get("relation") != "LEXICAL_CANDIDATE_ONLY":
                errors.append(f"{sid}: candidate relation must remain non-authoritative")
            if len(candidate.get("shared_terms", [])) < 2:
                errors.append(f"{sid}: candidate requires at least two shared terms")
            if not 0 <= candidate.get("score", -1) <= 1:
                errors.append(f"{sid}: candidate score outside [0, 1]")
        review = row.get("review", {})
        status = review.get("status")
        if approved:
            if status != "APPROVED" or row.get("relation_status") != "REVIEWED_MAPPED":
                errors.append(f"{sid}: approved links require REVIEWED_MAPPED / APPROVED")
            if not review.get("reviewer") or not review.get("rationale") or not review.get("evidence_refs"):
                errors.append(f"{sid}: approval requires reviewer, rationale and evidence references")
            if not re.fullmatch(r"[0-9a-f]{40}", review.get("reviewed_commit") or ""):
                errors.append(f"{sid}: approval requires exact reviewed commit SHA")
            if not set(approved_ids).issubset(set(candidate_ids)):
                errors.append(f"{sid}: approved links must originate from candidate links")
        elif status == "APPROVED" or row.get("relation_status") == "REVIEWED_MAPPED":
            errors.append(f"{sid}: mapped status cannot be asserted without approved links")
        if status == "NO_MAPPING" and (approved or not review.get("rationale") or not review.get("reviewer")):
            errors.append(f"{sid}: NO_MAPPING requires reviewer rationale and no approved links")
        if status == "NOT_REVIEWED" and (approved or review.get("reviewer") or review.get("reviewed_commit")):
            errors.append(f"{sid}: unreviewed row cannot carry approval metadata")
    counts = crosswalk.get("counts", {})
    if counts.get("scenario_rows") != len(rows) or counts.get("candidate_links") != candidate_count or counts.get("approved_links") != approved_count:
        errors.append("crosswalk summary counts do not match row contents")
    if crosswalk.get("status") != "candidate_crosswalk_not_coverage_evidence":
        errors.append("crosswalk status must not imply implementation or coverage")
    return errors


def main() -> int:
    matrix_bytes = MATRIX_PATH.read_bytes()
    catalog_bytes = CATALOG_PATH.read_bytes()
    matrix = json.loads(matrix_bytes)
    catalog = json.loads(catalog_bytes)
    crosswalk = json.loads(CROSSWALK_PATH.read_text(encoding="utf-8"))
    expected = crosswalk.get("sources", {})
    if expected.get("operational_matrix_blob_sha") != git_blob_sha(matrix_bytes):
        raise SystemExit("operational matrix changed: regenerate crosswalk before review")
    if expected.get("canonical_catalog_blob_sha") != git_blob_sha(catalog_bytes):
        raise SystemExit("canonical event catalog changed: regenerate crosswalk before review")
    errors = validate(matrix, catalog, crosswalk)
    if errors:
        raise SystemExit("\\n".join(errors))
    print(f"PASS: {len(crosswalk['rows'])} scenario rows; {crosswalk['counts']['candidate_links']} lexical candidates")
    print("PASS: all candidate references resolve to E001-E160; no coverage status is promoted")
    print(f"STATUS: approved_links={crosswalk['counts']['approved_links']} (human review required)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
