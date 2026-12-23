"""Run the predeclared W2.7 held-out alternative comparison.

Example smoke run:
    python benchmarks/evaluate_tic_bootstrap_alternatives.py --trials 2 --replicates 3
Full protocol:
    --trials 200 --replicates 500 --seed 2026122307
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from imia.tic_bootstrap_alternatives import (  # noqa: E402
    evaluate_heldout_alternatives,
    heldout_population_scenarios,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-sizes", nargs="+", type=int, default=[8, 12])
    parser.add_argument("--trials", type=int, default=200)
    parser.add_argument("--replicates", type=int, default=500)
    parser.add_argument("--seed", type=int, default=2026122307)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = evaluate_heldout_alternatives(
        heldout_population_scenarios(), sample_sizes=args.sample_sizes,
        trials=args.trials, replicates=args.replicates, seed=args.seed,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "analysis": report["analysis"], "output": str(args.output),
        "cells": sum(len(x["sample_size_results"]) for x in report["scenarios"]),
        "trials_per_cell": report["trials_per_cell"],
        "replicates_per_stochastic_trial": report["replicates_per_stochastic_trial"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
