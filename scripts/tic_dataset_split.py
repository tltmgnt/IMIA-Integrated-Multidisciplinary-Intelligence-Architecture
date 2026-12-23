#!/usr/bin/env python3
"""Validate TIC train/validation/test assignments against a frozen item inventory.

This checks declared item and leakage-group separation. It cannot discover
relationships omitted from the inventory or establish representativeness.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

try:
    import jsonschema
except ImportError as exc:  # pragma: no cover - CLI environment
    raise SystemExit(
        "JSON Schema validation requires: pip install -e '.[annotation-test]'"
    ) from exc

ROOT = Path(__file__).resolve().parents[1]
SPLIT_SCHEMA = ROOT / "schemas" / "tic_dataset_split.schema.json"


class SplitValidationError(ValueError):
    """Raised when split assignments or custody invariants are violated."""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_json(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SplitValidationError(f"cannot read JSON file {path}: {exc}") from exc


def _read_jsonl(path: Path):
    try:
        raw = Path(path).read_bytes()
        decoded = raw.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        raise SplitValidationError(f"cannot read UTF-8 inventory {path}: {exc}") from exc
    records = []
    required = {"item_id", "domain", "source_batch_id", "leakage_group_id"}
    for line_number, line in enumerate(decoded.splitlines(), 1):
        if not line.strip():
            raise SplitValidationError(f"blank inventory line {line_number} is not permitted")
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise SplitValidationError(f"invalid JSON on inventory line {line_number}: {exc}") from exc
        if not isinstance(record, dict) or set(record) != required:
            raise SplitValidationError(
                f"inventory line {line_number} must contain exactly {sorted(required)}"
            )
        if any(not isinstance(record[key], str) or not record[key].strip() for key in required):
            raise SplitValidationError(f"inventory line {line_number} has an empty/non-string field")
        records.append(record)
    if not records:
        raise SplitValidationError("item inventory must contain at least one record")
    return raw, records



def validate_signed_source_custody(split_manifest, register_path, trusted_public_key_path,
                                    batch_manifests_dir, batch_annotations_dir):
    """Verify a trusted Ed25519 signature and reconcile original batch files."""
    import base64
    import hashlib
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    split = split_manifest if isinstance(split_manifest, dict) else _read_json(split_manifest)
    register_raw, register = Path(register_path).read_bytes(), _read_json(register_path)
    schema = _read_json(ROOT / "schemas" / "tic_source_batch_register.schema.json")
    errors = list(jsonschema.Draft202012Validator(
        schema, format_checker=jsonschema.FormatChecker()
    ).iter_errors(register))
    if errors:
        raise SplitValidationError(
            "source register schema validation failed: " + "; ".join(e.message for e in errors)
        )
    try:
        public_key = serialization.load_pem_public_key(Path(trusted_public_key_path).read_bytes())
        if not isinstance(public_key, Ed25519PublicKey):
            raise TypeError("trusted public key must be Ed25519")
        signature = base64.b64decode(register["signature"], validate=True)
        payload = {key: value for key, value in register.items() if key != "signature"}
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                               ensure_ascii=False).encode("utf-8")
        public_key.verify(signature, canonical)
    except (OSError, ValueError, TypeError, InvalidSignature) as exc:
        raise SplitValidationError(f"source register signature verification failed: {exc}") from exc

    register_by_id = {}
    for batch in register["batches"]:
        if batch["batch_id"] in register_by_id:
            raise SplitValidationError(f"duplicate source register batch: {batch['batch_id']!r}")
        register_by_id[batch["batch_id"]] = batch
    split_roles = split["source_batches"]
    if set(register_by_id) != set(split_roles):
        raise SplitValidationError("source register batch IDs do not exactly match split manifest")
    for batch_id, expected_role in split_roles.items():
        record = register_by_id[batch_id]
        if record["dataset_role"] != expected_role:
            raise SplitValidationError(
                f"source batch {batch_id!r} role mismatch: split={expected_role!r}, "
                f"signed register={record['dataset_role']!r}"
            )
        if record["dataset_role"] == "pilot":
            raise SplitValidationError(f"pilot batch {batch_id!r} cannot enter evaluation splits")
        manifest_path = Path(batch_manifests_dir) / f"{batch_id}.json"
        annotation_path = Path(batch_annotations_dir) / f"{batch_id}.jsonl"
        try:
            manifest_raw = manifest_path.read_bytes()
            annotations_raw = annotation_path.read_bytes()
        except OSError as exc:
            raise SplitValidationError(f"missing source artifact for batch {batch_id!r}: {exc}") from exc
        if hashlib.sha256(manifest_raw).hexdigest() != record["manifest_sha256"]:
            raise SplitValidationError(f"source batch {batch_id!r} manifest digest mismatch")
        if hashlib.sha256(annotations_raw).hexdigest() != record["annotations_sha256"]:
            raise SplitValidationError(f"source batch {batch_id!r} annotation digest mismatch")
        try:
            original_manifest = json.loads(manifest_raw.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise SplitValidationError(f"source batch {batch_id!r} manifest is invalid JSON: {exc}") from exc
        if original_manifest.get("batch_id") != batch_id:
            raise SplitValidationError(f"source batch {batch_id!r} original manifest ID mismatch")
        if original_manifest.get("dataset_role") != expected_role:
            raise SplitValidationError(f"source batch {batch_id!r} original manifest role mismatch")

    return {
        "status": "verified",
        "register_id": register["register_id"],
        "signer_id": register["signer_id"],
        "batch_count": len(register_by_id),
        "register_sha256": _sha256(register_raw),
        "trusted_public_key_sha256": _sha256(Path(trusted_public_key_path).read_bytes()),
        "signature_algorithm": "Ed25519",
        "original_manifests_and_annotation_exports_reconciled": True,
    }


def validate_dataset_split(
    split_manifest_path: Path,
    inventory_path: Path,
    source_register_path=None,
    trusted_public_key_path=None,
    batch_manifests_dir=None,
    batch_annotations_dir=None,
):
    """Validate schema, item coverage, batch-role custody, and group isolation."""
    manifest_raw = Path(split_manifest_path).read_bytes()
    manifest = _read_json(split_manifest_path)
    schema = _read_json(SPLIT_SCHEMA)
    errors = list(jsonschema.Draft202012Validator(
        schema, format_checker=jsonschema.FormatChecker()
    ).iter_errors(manifest))
    if errors:
        detail = "; ".join(error.message for error in errors)
        raise SplitValidationError(f"split manifest schema validation failed: {detail}")

    custody_args = (
        source_register_path,
        trusted_public_key_path,
        batch_manifests_dir,
        batch_annotations_dir,
    )
    if any(value is not None for value in custody_args) and not all(
        value is not None for value in custody_args
    ):
        raise SplitValidationError(
            "signed source custody requires --source-register, --trusted-public-key, "
            "--batch-manifests-dir, and --batch-annotations-dir together"
        )
    signed_custody = None
    if all(value is not None for value in custody_args):
        signed_custody = validate_signed_source_custody(
            manifest,
            source_register_path,
            trusted_public_key_path,
            batch_manifests_dir,
            batch_annotations_dir,
        )

    inventory_raw, inventory = _read_jsonl(inventory_path)
    inventory_by_id = {}
    for record in inventory:
        item_id = record["item_id"]
        if item_id in inventory_by_id:
            raise SplitValidationError(f"duplicate item_id in inventory: {item_id!r}")
        inventory_by_id[item_id] = record

    assignment_by_id = {}
    groups_to_splits = defaultdict(set)
    counts = Counter()
    domains = Counter()
    for assignment in manifest["assignments"]:
        item_id = assignment["item_id"]
        if item_id in assignment_by_id:
            raise SplitValidationError(f"duplicate item assignment: {item_id!r}")
        assignment_by_id[item_id] = assignment
        split = assignment["split"]
        counts[split] += 1
        domains[(assignment["domain"], split)] += 1
        groups_to_splits[assignment["leakage_group_id"]].add(split)

        batch_id = assignment["source_batch_id"]
        if batch_id not in manifest["source_batches"]:
            raise SplitValidationError(
                f"item {item_id!r} references undeclared source batch {batch_id!r}"
            )
        if manifest["source_batches"][batch_id] != split:
            raise SplitValidationError(
                f"source batch {batch_id!r} role does not match item {item_id!r} split {split!r}"
            )
        if item_id not in inventory_by_id:
            raise SplitValidationError(f"assignment references unknown inventory item {item_id!r}")
        source = inventory_by_id[item_id]
        for field in ("domain", "source_batch_id", "leakage_group_id"):
            if assignment[field] != source[field]:
                raise SplitValidationError(
                    f"item {item_id!r} {field} differs between assignment and inventory"
                )

    missing = sorted(set(inventory_by_id) - set(assignment_by_id))
    extra = sorted(set(assignment_by_id) - set(inventory_by_id))
    if missing or extra:
        raise SplitValidationError(
            f"assignment coverage mismatch; unassigned={missing}, unknown={extra}"
        )

    leaked_groups = {
        group_id: sorted(splits)
        for group_id, splits in groups_to_splits.items()
        if len(splits) > 1
    }
    if leaked_groups:
        examples = list(sorted(leaked_groups.items()))[:10]
        raise SplitValidationError(f"leakage groups span multiple splits: {examples}")

    # Every declared source batch must be used; unused entries can hide custody drift.
    used_batches = {a["source_batch_id"] for a in manifest["assignments"]}
    unused_batches = sorted(set(manifest["source_batches"]) - used_batches)
    if unused_batches:
        raise SplitValidationError(f"declared source batches are unused: {unused_batches}")

    return {
        "report_metric": "imia_tic_dataset_split_custody_v1",
        "split_id": manifest["split_id"],
        "validation_status": "valid",
        "provenance": {
            "split_manifest_sha256": _sha256(manifest_raw),
            "inventory_jsonl_sha256": _sha256(inventory_raw),
        },
        "coverage": {
            "item_count": len(inventory_by_id),
            "assignment_count": len(assignment_by_id),
            "split_counts": {key: counts.get(key, 0) for key in ("train", "validation", "test")},
            "domain_split_counts": {
                f"{domain}|{split}": count
                for (domain, split), count in sorted(domains.items())
            },
            "source_batch_count": len(used_batches),
            "leakage_group_count": len(groups_to_splits),
            "cross_split_leakage_group_count": 0,
        },
        "custody": {
            "source_batch_roles_match_splits": True,
            "signed_source_batch_custody": signed_custody or {"status": "not_supplied"},
            "declared_source_batch_roles_exclude_pilot": True,
            "every_inventory_item_assigned_once": True,
            "leakage_groups_confined_to_one_split": True,
            "manifest_frozen": manifest["frozen"],
        },
        "limitations": [
            "Validation only detects leakage represented by the supplied leakage_group_id values.",
            "It does not discover semantic, temporal, source, or near-duplicate dependencies absent from the inventory.",
            (
                "Source-batch roles are asserted by the split manifest; signed source custody "
                "was not supplied."
                if signed_custody is None
                else "Source-batch roles and original source artifacts were reconciled against the externally trusted signed register."
            ),
            "A valid split does not establish representativeness, statistical power, or scientific validity.",
            "The test split must remain access-controlled and be evaluated only after candidate selection is locked.",
        ],
        "scientific_truth_established": False,
        "weights_calibrated": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split-manifest", required=True, type=Path)
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--source-register", type=Path, help="Signed source batch register JSON")
    parser.add_argument("--trusted-public-key", type=Path, help="Externally trusted Ed25519 public key PEM")
    parser.add_argument("--batch-manifests-dir", type=Path, help="Directory containing original <batch_id>.json manifests")
    parser.add_argument("--batch-annotations-dir", type=Path, help="Directory containing original <batch_id>.jsonl exports")
    parser.add_argument("--output", type=Path, help="Write JSON report; default stdout")
    args = parser.parse_args(argv)
    try:
        report = validate_dataset_split(
            args.split_manifest,
            args.inventory,
            args.source_register,
            args.trusted_public_key,
            args.batch_manifests_dir,
            args.batch_annotations_dir,
        )
    except (SplitValidationError, OSError, ValueError) as exc:
        print(f"tic dataset split: error: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
