#!/usr/bin/env python3
"""Verify a signed, one-time TIC held-out test evaluation ledger.

The ledger provides tamper-evident authorization and evaluation records. It
cannot enforce file permissions, prevent copying, or prove the evaluator did
not access a test set outside this process.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import sys
from datetime import datetime
from pathlib import Path

try:
    import jsonschema
except ImportError as exc:  # pragma: no cover - CLI environment
    raise SystemExit("Install with: pip install -e '.[annotation-test]'") from exc

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas" / "tic_test_evaluation.schema.json"


class EvaluationLedgerError(ValueError):
    """Raised when the held-out evaluation ledger is invalid."""


def canonical_json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def signed_event_digest(event) -> str:
    return sha256_bytes(canonical_json_bytes(event))


def sign_event(event, private_key):
    """Return a copy of an event signed over canonical JSON without signature."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    if not isinstance(private_key, Ed25519PrivateKey):
        raise TypeError("private key must be Ed25519")
    payload = {key: value for key, value in event.items() if key != "signature"}
    signed = dict(payload)
    signed["signature"] = base64.b64encode(
        private_key.sign(canonical_json_bytes(payload))
    ).decode("ascii")
    return signed


def _load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise EvaluationLedgerError(f"cannot read JSON file {path}: {exc}") from exc


def _parse_time(value, field):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("timezone is required")
        return parsed
    except (TypeError, ValueError) as exc:
        raise EvaluationLedgerError(f"invalid {field}: {exc}") from exc


def _verify_event(event, public_key):
    from cryptography.exceptions import InvalidSignature
    payload = {key: value for key, value in event.items() if key != "signature"}
    try:
        signature = base64.b64decode(event["signature"], validate=True)
        public_key.verify(signature, canonical_json_bytes(payload))
    except (ValueError, TypeError, InvalidSignature) as exc:
        raise EvaluationLedgerError(
            f"{event.get('event_type', 'unknown')} signature verification failed"
        ) from exc


def validate_test_evaluation_ledger(
    ledger_path, trusted_custodian_public_key_path, trusted_evaluator_public_key_path, split_manifest_path,
    test_inventory_path, candidate_path, report_artifact_path,
):
    """Verify the two-event signed ledger and all bound artifact digests."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    ledger_raw = Path(ledger_path).read_bytes()
    ledger = _load_json(ledger_path)
    schema = _load_json(SCHEMA)
    errors = list(jsonschema.Draft202012Validator(
        schema, format_checker=jsonschema.FormatChecker()
    ).iter_errors(ledger))
    if errors:
        raise EvaluationLedgerError(
            "ledger schema validation failed: " + "; ".join(error.message for error in errors)
        )

    try:
        custodian_key = serialization.load_pem_public_key(Path(trusted_custodian_public_key_path).read_bytes())
        evaluator_key = serialization.load_pem_public_key(Path(trusted_evaluator_public_key_path).read_bytes())
    except (OSError, ValueError, TypeError) as exc:
        raise EvaluationLedgerError(f"cannot load trusted role public key: {exc}") from exc
    if not isinstance(custodian_key, Ed25519PublicKey) or not isinstance(evaluator_key, Ed25519PublicKey):
        raise EvaluationLedgerError("trusted custodian and evaluator keys must both be Ed25519")
    if custodian_key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw) == evaluator_key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw):
        raise EvaluationLedgerError("custodian and evaluator public keys must be distinct")

    authorization, evaluation = ledger["events"]
    _verify_event(authorization, custodian_key)
    if authorization["ledger_id"] != ledger["ledger_id"]:
        raise EvaluationLedgerError("authorization event ledger ID does not match ledger envelope")
    if authorization["split_id"] != ledger["split_id"]:
        raise EvaluationLedgerError("authorization event split ID does not match ledger envelope")
    _verify_event(evaluation, evaluator_key)

    # Check role separation before chain linkage so an identity violation is
    # reported directly, even when the completion event still references the
    # original authorization digest.
    if authorization["custodian_id"] == authorization["evaluator_id"]:
        raise EvaluationLedgerError("custodian and evaluator identities must be distinct")

    auth_digest = signed_event_digest(authorization)
    if evaluation["previous_event_sha256"] != auth_digest:
        raise EvaluationLedgerError("event hash chain is broken")
    if evaluation["authorization_event_sha256"] != auth_digest:
        raise EvaluationLedgerError("evaluation does not reference its authorization event")
    if authorization["evaluator_id"] != evaluation["evaluator_id"]:
        raise EvaluationLedgerError("evaluator identity differs between authorization and evaluation")
    if authorization["candidate_sha256"] != evaluation["candidate_sha256"]:
        raise EvaluationLedgerError("candidate digest differs from preregistered candidate")
    if authorization["protocol_version"] != evaluation["protocol_version"]:
        raise EvaluationLedgerError("protocol version differs from preregistration")
    if set(evaluation["metrics"]) != set(authorization["preregistered_metric_ids"]):
        raise EvaluationLedgerError("reported metric IDs differ from preregistered metric IDs")
    if any(not math.isfinite(value) for value in evaluation["metrics"].values()):
        raise EvaluationLedgerError("metric values must be finite numbers")
    if _parse_time(evaluation["evaluated_at"], "evaluated_at") <= _parse_time(
        authorization["authorized_at"], "authorized_at"
    ):
        raise EvaluationLedgerError("evaluation must occur after access authorization")

    split_raw = Path(split_manifest_path).read_bytes()
    inventory_raw = Path(test_inventory_path).read_bytes()
    candidate_raw = Path(candidate_path).read_bytes()
    report_raw = Path(report_artifact_path).read_bytes()
    if sha256_bytes(split_raw) != ledger["split_manifest_sha256"]:
        raise EvaluationLedgerError("split manifest digest mismatch")
    if sha256_bytes(candidate_raw) != authorization["candidate_sha256"]:
        raise EvaluationLedgerError("candidate artifact digest mismatch")
    if sha256_bytes(report_raw) != evaluation["report_sha256"]:
        raise EvaluationLedgerError("evaluation report digest mismatch")

    # Bind the supplied test inventory to the frozen split's test assignments.
    try:
        split_manifest = json.loads(split_raw.decode("utf-8"))
        inventory_records = [json.loads(line) for line in inventory_raw.decode("utf-8").splitlines()]
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise EvaluationLedgerError(f"split or inventory artifact is invalid: {exc}") from exc
    if split_manifest.get("split_id") != ledger["split_id"]:
        raise EvaluationLedgerError("ledger split ID does not match frozen split manifest")
    if sha256_bytes(inventory_raw) != ledger["test_inventory_sha256"]:
        raise EvaluationLedgerError("test inventory digest mismatch")
    test_ids = {
        item["item_id"] for item in split_manifest["assignments"]
        if item["split"] == "test"
    }
    inventory_ids = {item["item_id"] for item in inventory_records}
    if not inventory_ids or len(inventory_ids) != len(inventory_records):
        raise EvaluationLedgerError("test inventory must be nonempty with unique item IDs")
    if inventory_ids != test_ids:
        raise EvaluationLedgerError("test inventory item IDs do not match frozen test split")
    return {
        "report_metric": "imia_tic_one_time_test_evaluation_v1",
        "validation_status": "valid",
        "ledger_id": ledger["ledger_id"],
        "split_id": ledger["split_id"],
        "evaluator_id": evaluation["evaluator_id"],
        "event_count": 2,
        "evaluation_count": 1,
        "candidate_sha256": evaluation["candidate_sha256"],
        "protocol_version": evaluation["protocol_version"],
        "preregistered_metric_ids": sorted(authorization["preregistered_metric_ids"]),
        "reported_metric_ids": sorted(evaluation["metrics"]),
        "metrics": evaluation["metrics"],
        "provenance": {
            "ledger_sha256": sha256_bytes(ledger_raw),
            "split_manifest_sha256": sha256_bytes(split_raw),
            "test_inventory_sha256": sha256_bytes(inventory_raw),
            "trusted_custodian_public_key_sha256": sha256_bytes(Path(trusted_custodian_public_key_path).read_bytes()),
            "trusted_evaluator_public_key_sha256": sha256_bytes(Path(trusted_evaluator_public_key_path).read_bytes()),
            "candidate_sha256": sha256_bytes(candidate_raw),
            "evaluation_report_sha256": sha256_bytes(report_raw),
        },
        "limitations": [
            "The signed ledger is tamper-evident only relative to the externally trusted public key.",
            "This validator does not enforce filesystem, object-store, or network access controls.",
            "It cannot prevent copying, unrecorded access, or repeated evaluation outside this ledger.",
            "A single ledger records one authorized final evaluation; operational enforcement requires an access-controlled service and immutable append-only storage.",
            "Metric values and report contents are recorded, not independently recomputed or scientifically validated.",
        ],
        "scientific_truth_established": False,
        "candidate_quality_established": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--trusted-custodian-public-key", required=True, type=Path)
    parser.add_argument("--trusted-evaluator-public-key", required=True, type=Path)
    parser.add_argument("--split-manifest", required=True, type=Path)
    parser.add_argument("--test-inventory", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--report-artifact", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        report = validate_test_evaluation_ledger(
            args.ledger, args.trusted_custodian_public_key, args.trusted_evaluator_public_key, args.split_manifest,
            args.test_inventory, args.candidate, args.report_artifact,
        )
    except (EvaluationLedgerError, OSError, ValueError) as exc:
        print(f"tic test evaluation: error: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
