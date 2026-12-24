"""CLI intake and validation for externally produced six-campaign assurance evidence.

This module evaluates submitted campaign records and signed independent-review
attestations. It does not execute experiments, produce proofs, or invent reviews.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
from typing import Any

from imia.campaign_execution_attestation import CampaignExecutionAttestationRegistry
from imia.campaign_evidence_registry import (
    CampaignEvidenceRegistry,
    canonical_digest,
)
from imia.independent_review_registry import IndependentReviewRegistry
from imia.six_campaign_execution_gate import evaluate_cycle

SCHEMA = "imia.six-campaign-assurance-input.v1"


def build_assurance_input(
    registry: CampaignEvidenceRegistry,
    *,
    cycle_id: str,
    formal_checks: dict[str, dict[str, Any]],
    adversarial_reviews: dict[str, dict[str, Any]],
    independent_reviews: dict[str, dict[str, Any]],
    review_registry: IndependentReviewRegistry | None = None,
    review_attestation_ids: dict[str, str] | None = None,
    execution_registry: CampaignExecutionAttestationRegistry | None = None,
    execution_attestation_ids: dict[str, dict[str, str]] | None = None,
    execution_artifacts: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Serialize externally collected evidence without serializing signing keys."""
    if not isinstance(registry, CampaignEvidenceRegistry):
        raise TypeError("registry must be a CampaignEvidenceRegistry")
    if not isinstance(cycle_id, str) or not cycle_id.strip():
        raise ValueError("cycle_id must be a non-empty string")
    for name, value in (
        ("formal_checks", formal_checks),
        ("adversarial_reviews", adversarial_reviews),
        ("independent_reviews", independent_reviews),
    ):
        if not isinstance(value, dict):
            raise TypeError(f"{name} must be a mapping")
    if review_registry is not None and not isinstance(
        review_registry, IndependentReviewRegistry
    ):
        raise TypeError("review_registry must be an IndependentReviewRegistry or None")
    if review_attestation_ids is None:
        review_attestation_ids = {}
    if not isinstance(review_attestation_ids, dict):
        raise TypeError("review_attestation_ids must be a mapping")
    if execution_registry is not None and not isinstance(
        execution_registry, CampaignExecutionAttestationRegistry
    ):
        raise TypeError("execution_registry must be a CampaignExecutionAttestationRegistry or None")
    if execution_attestation_ids is None:
        execution_attestation_ids = {}
    if execution_artifacts is None:
        execution_artifacts = {}
    if not isinstance(execution_attestation_ids, dict) or not isinstance(
        execution_artifacts, dict
    ):
        raise TypeError("execution attestation IDs and artifacts must be mappings")
    bundle = {
        "schema": SCHEMA,
        "cycle_id": cycle_id,
        "registry": registry.to_dict(),
        "formal_checks": deepcopy(formal_checks),
        "adversarial_reviews": deepcopy(adversarial_reviews),
        "independent_reviews": deepcopy(independent_reviews),
        "review_registry": (
            review_registry.snapshot() if review_registry is not None else None
        ),
        "review_attestation_ids": deepcopy(review_attestation_ids),
        "execution_registry": (
            execution_registry.snapshot() if execution_registry is not None else None
        ),
        "execution_attestation_ids": deepcopy(execution_attestation_ids),
        "execution_artifacts": deepcopy(execution_artifacts),
    }
    # Ensure the exported bundle is canonical JSON data before it leaves process.
    return json.loads(json.dumps(bundle, sort_keys=True, allow_nan=False))


def evaluate_assurance_input(
    bundle: Any,
    *,
    signing_key: bytes | None = None,
    execution_signing_key: bytes | None = None,
) -> dict[str, Any]:
    """Evaluate a serialized evidence bundle; missing trust material fails closed."""
    if not isinstance(bundle, dict) or bundle.get("schema") != SCHEMA:
        raise ValueError("unsupported six-campaign assurance input schema")
    cycle_id = bundle.get("cycle_id")
    if not isinstance(cycle_id, str) or not cycle_id.strip():
        raise ValueError("cycle_id must be a non-empty string")
    registry_data = bundle.get("registry")
    if not isinstance(registry_data, dict):
        raise TypeError("registry snapshot must be an object")
    registry = CampaignEvidenceRegistry.from_dict(registry_data)

    review_registry = None
    review_snapshot = bundle.get("review_registry")
    review_registry_status = "NOT_PROVIDED"
    if review_snapshot is not None:
        if signing_key is None:
            review_registry_status = "SIGNING_KEY_REQUIRED"
        else:
            review_registry = IndependentReviewRegistry.from_snapshot(
                review_snapshot, signing_key=signing_key,
            )
            review_registry_status = "AUTHENTICATED"

    execution_registry = None
    execution_snapshot = bundle.get("execution_registry")
    execution_registry_status = "NOT_PROVIDED"
    if execution_snapshot is not None:
        if execution_signing_key is None:
            execution_registry_status = "SIGNING_KEY_REQUIRED"
        else:
            execution_registry = CampaignExecutionAttestationRegistry.from_snapshot(
                execution_snapshot, signing_key=execution_signing_key,
            )
            execution_registry_status = "AUTHENTICATED"

    formal_checks = bundle.get("formal_checks", {})
    adversarial_reviews = bundle.get("adversarial_reviews", {})
    independent_reviews = bundle.get("independent_reviews", {})
    attestation_ids = bundle.get("review_attestation_ids", {})
    report = evaluate_cycle(
        registry,
        cycle_id=cycle_id,
        formal_checks=formal_checks,
        adversarial_reviews=adversarial_reviews,
        independent_reviews=independent_reviews,
        review_registry=review_registry,
        review_attestation_ids=attestation_ids,
        require_authenticated_reviews=True,
        execution_registry=execution_registry,
        execution_attestation_ids=bundle.get("execution_attestation_ids", {}),
        execution_artifacts=bundle.get("execution_artifacts", {}),
        require_authenticated_execution=True,
    )
    if review_registry_status == "SIGNING_KEY_REQUIRED":
        report["errors"].append(
            "host signing key is required to authenticate the independent-review registry"
        )
        report["status"] = "BLOCKED"
        report["cycle_complete"] = False
        report["cross_campaign_synthesis_ready"] = False
    if execution_registry_status == "SIGNING_KEY_REQUIRED":
        report["errors"].append(
            "host execution signing key is required to authenticate campaign executions"
        )
        report["status"] = "BLOCKED"
        report["cycle_complete"] = False
        report["cross_campaign_synthesis_ready"] = False
    report["assurance_input_schema"] = SCHEMA
    report["input_digest"] = canonical_digest(bundle)
    report["review_registry_status"] = review_registry_status
    report["execution_registry_status"] = execution_registry_status
    report["solution_claim"] = False
    report["theorem_verified"] = False
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="JSON assurance-input bundle")
    parser.add_argument("--out", help="optional path for the JSON assurance report")
    parser.add_argument(
        "--review-signing-key-env",
        default="IMIA_REVIEW_SIGNING_KEY_HEX",
        help="environment variable containing the review signing key as hex",
    )
    parser.add_argument(
        "--execution-signing-key-env",
        default="IMIA_EXECUTION_SIGNING_KEY_HEX",
        help="environment variable containing the execution signing key as hex",
    )
    args = parser.parse_args(argv)
    bundle = json.loads(Path(args.input).read_text(encoding="utf-8"))
    key_text = os.environ.get(args.review_signing_key_env)
    signing_key = bytes.fromhex(key_text) if key_text else None
    execution_key_text = os.environ.get(args.execution_signing_key_env)
    execution_signing_key = (
        bytes.fromhex(execution_key_text) if execution_key_text else None
    )
    report = evaluate_assurance_input(
        bundle, signing_key=signing_key,
        execution_signing_key=execution_signing_key,
    )
    rendered = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.out:
        destination = Path(args.out)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0 if report["cycle_complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
