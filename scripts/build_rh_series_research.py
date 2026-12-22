"""Emit an exact-arithmetic research artifact."""
import argparse
import json
from pathlib import Path
from imia.rh_series_research import research_report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, default=Path("artifacts/rh-series/report.json"))
    a = p.parse_args()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(research_report(), indent=2, sort_keys=True) + "\n",
                        encoding="utf-8")
