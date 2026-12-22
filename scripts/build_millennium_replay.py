"""Build replay artifacts from the candidate ledger and optional manifests."""
import argparse
import json
from pathlib import Path
from imia.millennium_replay import build_replay


def build(candidates, manifests, output):
    ledger = json.loads(candidates.read_text(encoding="utf-8"))
    if ledger.get("schema") != "imia.millennium.candidates.v1":
        raise ValueError("unsupported candidate ledger")
    supplied = [] if manifests is None else json.loads(manifests.read_text(encoding="utf-8"))
    if not isinstance(supplied, list):
        raise ValueError("manifest file must contain a list")
    result = build_replay(ledger["candidates"], supplied)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--candidates", type=Path, default=Path("artifacts/millennium-candidates/candidates.json"))
    p.add_argument("--manifests", type=Path)
    p.add_argument("--output", type=Path, default=Path("artifacts/millennium-replay/report.json"))
    a = p.parse_args()
    r = build(a.candidates, a.manifests, a.output)
    print("Checks:", r["check_count"], "Unchecked:", len(r["unchecked_candidate_ids"]))
