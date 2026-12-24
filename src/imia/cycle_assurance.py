"""CLI adapter for the existing fail-closed six-campaign assurance gate.

This module consumes explicit evidence records; it never invents reproduction,
formal-check, adversarial-review, or independent-review records.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.independent_review_registry import IndependentReviewRegistry
from imia.six_campaign_execution_gate import evaluate_cycle


def _read_object(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return value


def assess_cycle(
    registry_data: dict[str, Any],
    *,
    cycle_id: str,
    formal_checks: dict[str, dict[str, Any]],
    adversarial_reviews: dict[str, dict[str, Any]],
    independent_reviews: dict[str, dict[str, Any]],
    review_registry_data: dict[str, Any] | None = None,
    review_attestation_ids: dict[str, str] | None = None,
    review_signing_key: bytes | None = None,
    require_authenticated_reviews: bool = True,
) -> dict[str, Any]:
    """Deserialize the supplied registry and evaluate the exact requested cycle."""
    registry = CampaignEvidenceRegistry.from_dict(registry_data)
    review_registry = None
    if review_registry_data is not None:
        if review_signing_key is None:
            raise ValueError("review_signing_key is required to verify the review registry")
        review_registry = IndependentReviewRegistry.from_snapshot(
            review_registry_data, signing_key=review_signing_key,
        )
    if require_authenticated_reviews and (
        review_registry is None or review_attestation_ids is None
    ):
        raise ValueError(
            "authenticated review mode requires a review registry and attestation IDs"
        )
    return evaluate_cycle(
        registry,
        cycle_id=cycle_id,
        formal_checks=formal_checks,
        adversarial_reviews=adversarial_reviews,
        independent_reviews=independent_reviews,
        review_registry=review_registry,
        review_attestation_ids=review_attestation_ids,
        require_authenticated_reviews=require_authenticated_reviews,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycle-id", required=True)
    parser.add_argument("--registry", required=True, help="CampaignEvidenceRegistry JSON")
    parser.add_argument("--formal-checks", required=True, help="Run-ID keyed JSON object")
    parser.add_argument("--adversarial-reviews", required=True, help="Run-ID keyed JSON object")
    parser.add_argument("--independent-reviews", required=True, help="Run-ID keyed JSON object")
    parser.add_argument("--review-registry", help="Signed independent-review registry snapshot JSON")
    parser.add_argument("--review-attestation-ids", help="Run-ID keyed attestation ID JSON object")
    review_mode = parser.add_mutually_exclusive_group()
    review_mode.add_argument(
        "--require-authenticated-reviews", dest="require_authenticated_reviews",
        action="store_true",
        help="Require a valid signed attestation for every independent review (default)",
    )
    review_mode.add_argument(
        "--allow-legacy-declared-reviews", dest="require_authenticated_reviews",
        action="store_false",
        help="Compatibility-only: allow declared reviewer metadata without authentication",
    )
    parser.set_defaults(require_authenticated_reviews=True)
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args(argv)

    result = assess_cycle(
        _read_object(args.registry),
        cycle_id=args.cycle_id,
        formal_checks=_read_object(args.formal_checks),
        adversarial_reviews=_read_object(args.adversarial_reviews),
        independent_reviews=_read_object(args.independent_reviews),
        review_registry_data=(
            _read_object(args.review_registry) if args.review_registry else None
        ),
        review_attestation_ids=(
            _read_object(args.review_attestation_ids)
            if args.review_attestation_ids else None
        ),
        review_signing_key=(
            bytes.fromhex(os.environ["IMIA_REVIEW_SIGNING_KEY_HEX"])
            if args.review_registry and os.environ.get("IMIA_REVIEW_SIGNING_KEY_HEX")
            else None
        ),
        require_authenticated_reviews=args.require_authenticated_reviews,
    )
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(destination)
    print(json.dumps({
        "cycle_id": result["cycle_id"],
        "status": result["status"],
        "campaigns_found": result["campaigns_found"],
        "campaigns_expected": result["campaigns_expected"],
        "errors": len(result["errors"]),
        "solution_claim": False,
        "theorem_verified": False,
        "output": str(destination),
    }, indent=2))
    return 0 if result["cycle_complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
