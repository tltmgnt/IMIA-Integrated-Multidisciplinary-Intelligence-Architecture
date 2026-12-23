"""CLI adapter for the existing fail-closed six-campaign assurance gate.

This module consumes explicit evidence records; it never invents reproduction,
formal-check, adversarial-review, or independent-review records.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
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
) -> dict[str, Any]:
    """Deserialize the supplied registry and evaluate the exact requested cycle."""
    registry = CampaignEvidenceRegistry.from_dict(registry_data)
    return evaluate_cycle(
        registry,
        cycle_id=cycle_id,
        formal_checks=formal_checks,
        adversarial_reviews=adversarial_reviews,
        independent_reviews=independent_reviews,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycle-id", required=True)
    parser.add_argument("--registry", required=True, help="CampaignEvidenceRegistry JSON")
    parser.add_argument("--formal-checks", required=True, help="Run-ID keyed JSON object")
    parser.add_argument("--adversarial-reviews", required=True, help="Run-ID keyed JSON object")
    parser.add_argument("--independent-reviews", required=True, help="Run-ID keyed JSON object")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args(argv)

    result = assess_cycle(
        _read_object(args.registry),
        cycle_id=args.cycle_id,
        formal_checks=_read_object(args.formal_checks),
        adversarial_reviews=_read_object(args.adversarial_reviews),
        independent_reviews=_read_object(args.independent_reviews),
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
