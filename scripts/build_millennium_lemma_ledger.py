"""Create a review ledger without inventing mathematical lemmas."""
import argparse
import hashlib
import json
from pathlib import Path
from imia.lemma_review import Review, validate_reviews


def build(graphs: Path, output: Path, candidates: Path | None = None) -> dict:
    raw = graphs.read_bytes()
    data = json.loads(raw)
    if data.get("schema") != "imia.millennium.strategy-graphs.v1":
        raise ValueError("unsupported graph schema")
    nodes = {}
    for strategy in data["strategies"]:
        pid = strategy["problem_id"]
        if pid in nodes:
            raise ValueError("duplicate problem")
        nodes[pid] = {n["id"] for n in strategy["nodes"]}
    if len(nodes) != 6:
        raise ValueError("expected six problems")
    records = json.loads(candidates.read_text()) if candidates else []
    reviews = [Review(**record) for record in records]
    validate_reviews(reviews, nodes)
    result = {
        "schema": "imia.millennium.lemma-ledger.v1",
        "graphs_sha256": hashlib.sha256(raw).hexdigest(),
        "proof_validity": "NOT_ASSESSED",
        "candidate_count": len(reviews),
        "problems": [{"problem_id": p, "candidate_count": sum(r.problem_id == p for r in reviews)}
                     for p in sorted(nodes)],
        "reviews": records,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--graphs", type=Path, default=Path("artifacts/millennium-strategies/graphs.json"))
    p.add_argument("--output", type=Path, default=Path("artifacts/millennium-lemma-ledger/ledger.json"))
    p.add_argument("--candidates", type=Path)
    a = p.parse_args()
    print("Candidate reviews:", build(a.graphs, a.output, a.candidates)["candidate_count"])
