"""Run known-truth coverage diagnostics for iid Rips persistence bootstrap.

From the repository root:
    python benchmarks/evaluate_tic_bootstrap_coverage.py --trials 10 --replicates 50

Results are descriptive benchmark evidence, not scientific confidence claims.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from imia.tic_bootstrap_validation import (  # noqa: E402
    evaluate_iid_bootstrap_coverage,
    synthetic_population_scenarios,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-sizes", nargs="+", type=int, default=[6, 9])
    parser.add_argument("--trials", type=int, default=10)
    parser.add_argument("--replicates", type=int, default=50)
    parser.add_argument("--seed", type=int, default=20261223)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    report = evaluate_iid_bootstrap_coverage(
        synthetic_population_scenarios(),
        sample_sizes=args.sample_sizes,
        trials=args.trials,
        replicates=args.replicates,
        seed=args.seed,
    )
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
        summary = {
            "analysis": report["analysis"],
            "coverage_summary": [
                {
                    "scenario_id": scenario["scenario_id"],
                    "sample_size": result["sample_size"],
                    "empirical_coverage": result["empirical_coverage"],
                    "wilson_95_monte_carlo_interval": result["coverage_monte_carlo_wilson_95"],
                    "unavailable_radius_trials": result["nonfinite_or_unavailable_radius_count"],
                }
                for scenario in report["scenarios"]
                for result in scenario["sample_size_results"]
            ],
        }
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
