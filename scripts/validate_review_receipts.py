#!/usr/bin/env python3
"""Validate submitted review receipt JSON against the repository schema."""
from __future__ import annotations
import json
import sys
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker, RefResolver

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_V1 = json.loads((ROOT / "research/paper1/review/review-receipt.schema.json").read_text())
SCHEMA_V2 = json.loads((ROOT / "research/paper1/review/signed-review-receipt-v2.schema.json").read_text())
RECEIPTS = ROOT / "research/paper1/review/receipts"
CAMPAIGNS = {"P1-RH", "P1-PNP", "P1-NS", "P1-YM", "P1-BSD", "P1-HODGE"}

def main() -> int:
    files = sorted(RECEIPTS.glob("*.json"))
    if not files:
        print("No receipt JSON files found; receipt CI runs only for receipt submissions.")
        return 0
    seen = set()
    for path in files:
        try:
            receipt = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"{path.name}: invalid JSON: {exc}") from exc
        if not isinstance(receipt, dict):
            raise ValueError(f"{path.name}: receipt root must be an object")
        version = receipt.get("schema")
        if version == "imia.independent_statement_review_receipt.v1":
            payload = receipt
            validator = Draft202012Validator(SCHEMA_V1, format_checker=FormatChecker())
        elif version == "imia.signed_independent_statement_review_receipt.v2":
            payload = receipt.get("payload")
            if not isinstance(payload, dict):
                raise ValueError(f"{path.name}: V2 payload must be an object")
            resolver = RefResolver.from_schema(
                SCHEMA_V2,
                store={"review-receipt.schema.json": SCHEMA_V1},
            )
            validator = Draft202012Validator(
                SCHEMA_V2, resolver=resolver, format_checker=FormatChecker()
            )
        else:
            raise ValueError(f"{path.name}: unsupported receipt schema {version!r}")
        campaign = payload.get("campaign_id")
        if campaign not in CAMPAIGNS:
            raise ValueError(f"{path.name}: unsupported campaign_id {campaign!r}")
        if path.stem != campaign:
            raise ValueError(f"{path.name}: filename must be {campaign}.json")
        if campaign in seen:
            raise ValueError(f"duplicate receipt for {campaign}")
        seen.add(campaign)
        errors = sorted(validator.iter_errors(receipt), key=lambda e: list(e.absolute_path))
        if errors:
            first = errors[0]
            location = "/".join(str(part) for part in first.absolute_path) or "<root>"
            raise ValueError(f"{path.name}: schema error at {location}: {first.message}")
        print(f"SCHEMA_VALID: {path.name}")
    print(f"RECEIPT_SCHEMA_VALIDATION: PASS ({len(files)} receipt(s))")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, TypeError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(2)
