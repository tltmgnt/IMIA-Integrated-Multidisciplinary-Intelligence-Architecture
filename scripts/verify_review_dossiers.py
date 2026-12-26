#!/usr/bin/env python3
"""Validate source/version bindings and pending state of the six review dossiers."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "research/paper1/official-source-register.json"
MANIFEST = ROOT / "research/millennium/official_pdf_ingestion_manifest.json"
LEDGER = ROOT / "research/paper1/review/review-receipt-ledger.json"
DOSSIERS = ROOT / "research/paper1/review/dossiers"
TRANSCRIPTION_COMMIT = "a6445c40d9b0d8e4dc450863cf2e2c2f1ff514e7"
SLUGS = {
    "P1-RH": "riemann-hypothesis",
    "P1-PNP": "p-vs-np",
    "P1-NS": "navier-stokes",
    "P1-YM": "yang-mills-mass-gap",
    "P1-BSD": "birch-swinnerton-dyer",
    "P1-HODGE": "hodge-conjecture",
}
REQUIRED_MARKERS = (
    "**NOT REVIEWED — work packet only.**",
    "PDF SHA-256 (verified against ingested artifact)",
    "PDF byte count:",
    "Transcription commit to review:",
    "Reviewer declaration",
    "Required review procedure",
    "Review checklist",
    "Decision record",
    "Decision: **PENDING**",
    "Assurance boundary",
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def main() -> int:
    register = json.loads(REGISTER.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    require(register.get("publisher") == "Clay Mathematics Institute",
            "unexpected official source-register publisher")
    records = manifest.get("records")
    require(isinstance(records, list) and len(records) == 6,
            "ingestion manifest must contain exactly six records")
    ledger_rows = {row.get("campaign_id"): row for row in ledger.get("campaigns", [])}
    require(set(ledger_rows) == set(SLUGS), "ledger campaign set differs from six dossiers")

    by_url = {}
    for record in records:
        artifact = record.get("artifact", {})
        url = artifact.get("source_url")
        require(isinstance(url, str) and url, "manifest record missing artifact.source_url")
        require(url not in by_url, f"duplicate source URL in manifest: {url}")
        by_url[url] = artifact

    problems = register.get("problems", {})
    require(len(problems) == 6, "source register must contain exactly six problems")
    checked = 0
    for campaign, slug in SLUGS.items():
        problem = next((p for p in problems.values()
                        if p.get("registry_campaign_id") == campaign), None)
        require(problem is not None, f"{campaign}: missing source-register entry")
        url = problem["url"]
        artifact = by_url.get(url)
        require(artifact is not None, f"{campaign}: no matching ingested PDF")
        digest = artifact.get("sha256")
        size = artifact.get("byte_count")
        require(isinstance(digest, str) and re.fullmatch(r"[a-f0-9]{64}", digest),
                f"{campaign}: invalid manifest SHA-256")
        require(isinstance(size, int) and size > 0, f"{campaign}: invalid PDF byte count")

        path = DOSSIERS / f"{slug}.md"
        require(path.is_file(), f"{campaign}: dossier missing: {path}")
        content = path.read_text(encoding="utf-8")
        expected = {
            "campaign id": f"- Campaign ID: `{campaign}`",
            "source URL": f"- Official PDF URL: {url}",
            "source hash": f"- PDF SHA-256 (verified against ingested artifact): `{digest}`",
            "byte count": f"- PDF byte count: {size}",
            "transcription commit": f"- Transcription commit to review: `{TRANSCRIPTION_COMMIT}`",
        }
        for label, marker in expected.items():
            require(marker in content, f"{campaign}: dossier {label} mismatch")
        for marker in REQUIRED_MARKERS:
            require(marker in content, f"{campaign}: missing required section/marker {marker!r}")
        row = ledger_rows[campaign]
        require(row.get("status") == "PENDING"
                and row.get("receipt_path") is None
                and row.get("receipt_sha256") is None,
                f"{campaign}: ledger must remain PENDING without a receipt")
        checked += 1

    index = (DOSSIERS / "README.md").read_text(encoding="utf-8")
    for slug in SLUGS.values():
        require(f"({slug}.md)" in index, f"dossier index missing link to {slug}.md")
    print(f"DOSSIERS_VERIFIED: {checked}/6")
    print("SOURCE_URL_HASH_SIZE_BINDINGS: PASS")
    print("TRANSCRIPTION_COMMIT_BINDINGS: PASS")
    print("REVIEW_CHECKLIST_AND_PENDING_LEDGER: PASS")
    print("MATHEMATICAL_REVIEW: NOT_ASSESSED")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        sys.exit(2)
