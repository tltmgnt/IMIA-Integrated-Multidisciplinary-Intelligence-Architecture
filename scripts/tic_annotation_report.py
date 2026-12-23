#!/usr/bin/env python3
"""Validate a TIC annotation batch and emit a provenance-aware reliability report.

No raw rationales or direct identifiers are copied into the report.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter\nfrom statistics import mean
from pathlib import Path

try:
    import jsonschema
except ImportError as exc:  # pragma: no cover - exercised by CLI users
    raise SystemExit(
        "JSON Schema validation requires the optional dependency: "
        "pip install -e '.[annotation-test]'"
    ) from exc

from imia.tic import analyze_ordinal_annotation_agreement


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_SCHEMA = ROOT / "schemas" / "tic_annotation_batch.schema.json"
ANNOTATION_SCHEMA = ROOT / "schemas" / "tic_gap_annotation.schema.json"


class BatchValidationError(ValueError):
    """Raised when batch data violates its schema or cross-file contract."""


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise BatchValidationError(f"cannot read JSON file {path}: {exc}") from exc


def _validate_schema(instance, schema_path: Path, label: str):
    schema = _read_json(schema_path)
    validator = jsonschema.Draft202012Validator(
        schema, format_checker=jsonschema.FormatChecker()
    )
    errors = sorted(validator.iter_errors(instance), key=lambda error: list(error.path))
    if errors:
        details = []
        for error in errors:
            location = "$" + "".join(
                f"[{part}]" if isinstance(part, int) else f".{part}"
                for part in error.absolute_path
            )
            details.append(f"{location}: {error.message}")
        raise BatchValidationError(f"{label} schema validation failed: " + "; ".join(details))


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_annotations(path: Path):
    try:
        raw = path.read_bytes()
        text = raw.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        raise BatchValidationError(f"cannot read UTF-8 JSONL file {path}: {exc}") from exc
    records = []
    validator = jsonschema.Draft202012Validator(_read_json(ANNOTATION_SCHEMA))
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            raise BatchValidationError(f"blank JSONL line {line_number} is not permitted")
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise BatchValidationError(f"invalid JSON on line {line_number}: {exc}") from exc
        errors = list(validator.iter_errors(record))
        if errors:
            message = "; ".join(error.message for error in errors)
            raise BatchValidationError(f"annotation line {line_number}: {message}")
        records.append(record)
    if not records:
        raise BatchValidationError("annotation JSONL must contain at least one record")
    return raw, records


def build_annotation_batch_report(
    manifest_path: Path,
    annotations_path: Path,
    *,
    context_bundle_path: Path | None = None,
):
    """Validate a manifest and JSONL export, then summarize coverage and agreement."""
    manifest_path = Path(manifest_path)
    annotations_path = Path(annotations_path)
    manifest_raw = manifest_path.read_bytes()
    manifest = _read_json(manifest_path)
    _validate_schema(manifest, MANIFEST_SCHEMA, "batch manifest")
    annotations_raw, annotations = _read_annotations(annotations_path)

    item_domains = {}
    ratings_by_item = {}
    annotator_items = Counter()
    annotator_ids = set()
    seen_annotator_item_pairs = set()
    for record in annotations:
        item_id = record["item_id"]
        domain = record["domain"]
        if item_id in item_domains and item_domains[item_id] != domain:
            raise BatchValidationError(
                f"item {item_id!r} is assigned to multiple domains"
            )
        pair = (item_id, record["annotator_id"])
        if pair in seen_annotator_item_pairs:
            raise BatchValidationError(
                f"annotator {record['annotator_id']!r} rated item {item_id!r} more than once"
            )
        seen_annotator_item_pairs.add(pair)
        item_domains[item_id] = domain
        ratings_by_item.setdefault(item_id, []).append(record["rating"])
        annotator_items[record["annotator_id"]] += 1
        annotator_ids.add(record["annotator_id"])

    actual_domains = set(item_domains.values())
    declared_domains = set(manifest["domains"])
    if not actual_domains.issubset(declared_domains):
        raise BatchValidationError(
            "annotation domains not declared in manifest: "
            + ", ".join(sorted(actual_domains - declared_domains))
        )
    if actual_domains != declared_domains:
        raise BatchValidationError(
            "every manifest domain must have at least one annotated item"
        )
    if len(ratings_by_item) != manifest["item_count"]:
        raise BatchValidationError(
            f"manifest item_count={manifest['item_count']} but JSONL contains "
            f"{len(ratings_by_item)} distinct items"
        )
    undercovered = {
        item_id: len(ratings)
        for item_id, ratings in ratings_by_item.items()
        if len(ratings) < manifest["minimum_annotators_per_item"]
    }

    context_digest_verified = None
    if context_bundle_path is not None:
        context_digest = _sha256(Path(context_bundle_path).read_bytes())
        context_digest_verified = context_digest == manifest["shared_context_sha256"]
        if not context_digest_verified:
            raise BatchValidationError(
                "shared context bundle SHA-256 does not match the batch manifest"
            )

    agreement = None
    agreement_status = "insufficient_annotator_coverage"
    if not undercovered:
        agreement = analyze_ordinal_annotation_agreement(annotations)
        agreement_status = "computed"

    per_domain = {}
    for domain in sorted(actual_domains):
        domain_items = [
            item_id for item_id, item_domain in item_domains.items()
            if item_domain == domain
        ]
        domain_records = [
            record for record in annotations if record["domain"] == domain
        ]
        domain_annotators = {record["annotator_id"] for record in domain_records}
        per_domain[domain] = {
            "item_count": len(domain_items),
            "annotation_count": len(domain_records),
            "annotator_count": len(domain_annotators),
            "items_below_minimum_coverage": sum(
                len(ratings_by_item[item_id]) < manifest["minimum_annotators_per_item"]
                for item_id in domain_items
            ),
        }

    report = {
        "report_metric": "imia_tic_annotation_batch_report_v1",
        "batch_id": manifest["batch_id"],
        "protocol_version": manifest["protocol_version"],
        "rubric_version": manifest["rubric_version"],
        "dataset_role": manifest["dataset_role"],
        "validation_status": "valid_with_coverage_gaps" if undercovered else "valid",
        "provenance": {
            "manifest_sha256": _sha256(manifest_raw),
            "annotations_jsonl_sha256": _sha256(annotations_raw),
            "shared_context_sha256": manifest["shared_context_sha256"],
            "shared_context_digest_verified": context_digest_verified,
        },
        "coverage": {
            "declared_item_count": manifest["item_count"],
            "observed_item_count": len(ratings_by_item),
            "annotation_count": len(annotations),
            "annotator_count": len(annotator_ids),
            "minimum_annotators_per_item": manifest["minimum_annotators_per_item"],
            "items_meeting_minimum": len(ratings_by_item) - len(undercovered),
            "items_below_minimum": len(undercovered),
            "undercovered_item_ids": sorted(undercovered),
            "ratings_per_item": {
                item_id: len(ratings)
                for item_id, ratings in sorted(ratings_by_item.items())
            },
            "per_domain": per_domain,
            "per_annotator_annotation_count_summary": {\n                "minimum": min(annotator_items.values()),\n                "maximum": max(annotator_items.values()),\n                "mean": mean(annotator_items.values()),\n            },
        },
        "agreement_status": agreement_status,
        "agreement": agreement,
        "privacy": {
            "raw_rationales_included": False,
            "direct_identifiers_included": False,
            "annotator_ids_included": False,
        },
        "interpretation_limits": [
            "Agreement measures rating reproducibility, not scientific truth or construct validity.",
            "A valid schema and complete batch manifest do not establish representative sampling.",
            "A pilot dataset must not be presented as held-out GSI calibration evidence.",
            "Missing ratings are not imputed; alpha is omitted when item coverage is insufficient.",
        ],
        "scientific_truth_established": False,
        "weights_calibrated": False,
    }
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--annotations", required=True, type=Path)
    parser.add_argument("--context-bundle", type=Path)
    parser.add_argument("--output", type=Path, help="Write JSON report to this path; default stdout")
    args = parser.parse_args(argv)
    try:
        report = build_annotation_batch_report(
            args.manifest, args.annotations, context_bundle_path=args.context_bundle
        )
    except (BatchValidationError, ValueError, OSError) as exc:
        print(f"tic annotation report: error: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
