"""Generate review-only strategy graphs from formalization drafts."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from imia.proof_strategy import draft_strategy


def build(drafts: Path, output: Path) -> dict:
    raw = drafts.read_bytes()
    data = json.loads(raw)
    if data.get("schema") != "imia.millennium.formalization-drafts.v1":
        raise ValueError("unsupported draft schema")
    specs = data["specifications"]
    if len(specs) != 6 or len({s["problem_id"] for s in specs}) != 6:
        raise ValueError("expected six distinct problems")
    if len({s["obligation_id"] for s in specs}) != 6:
        raise ValueError("duplicate obligation")
    if any(s["status"] != "DRAFT" for s in specs):
        raise ValueError("only draft specifications accepted")
    graphs = [draft_strategy(s["problem_id"], s["source_sha256"], s["obligation_id"])
              for s in specs]
    result = {"schema": "imia.millennium.strategy-graphs.v1",
              "drafts_sha256": hashlib.sha256(raw).hexdigest(),
              "proof_validity": "NOT_ASSESSED",
              "strategies": [asdict(g) for g in graphs]}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--drafts", type=Path, default=Path("artifacts/millennium-formalization/drafts.json"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/millennium-strategies/graphs.json"))
    args = parser.parse_args()
    print("Draft graphs:", len(build(args.drafts, args.output)["strategies"]))


if __name__ == "__main__":
    main()
