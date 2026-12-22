"""Build review candidates from explicit draft lemma statements."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from imia.lemma_candidates import generate_candidates, evaluate_candidate


def build(drafts: Path, graphs: Path, output: Path) -> dict:
    d, g = drafts.read_bytes(), graphs.read_bytes()
    ds, gs = json.loads(d), json.loads(g)
    if ds.get("schema") != "imia.millennium.formalization-drafts.v1":
        raise ValueError("unsupported draft schema")
    if gs.get("schema") != "imia.millennium.strategy-graphs.v1":
        raise ValueError("unsupported graph schema")
    if gs.get("drafts_sha256") != hashlib.sha256(d).hexdigest():
        raise ValueError("graph does not match draft input")
    if len(ds["specifications"]) != 6 or len(gs["strategies"]) != 6:
        raise ValueError("expected six specifications and strategies")
    reviews = generate_candidates(ds["specifications"], gs["strategies"])
    result = {"schema": "imia.millennium.candidates.v1",
              "drafts_sha256": hashlib.sha256(d).hexdigest(),
              "graphs_sha256": hashlib.sha256(g).hexdigest(),
              "candidate_count": len(reviews),
              "proof_validity": "NOT_ASSESSED",
              "candidates": [asdict(r) for r in reviews],
              "evaluations": [evaluate_candidate(r) for r in reviews]}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--drafts", type=Path, default=Path("artifacts/millennium-formalization/drafts.json"))
    p.add_argument("--graphs", type=Path, default=Path("artifacts/millennium-strategies/graphs.json"))
    p.add_argument("--output", type=Path, default=Path("artifacts/millennium-candidates/candidates.json"))
    a = p.parse_args()
    print("Candidates:", build(a.drafts, a.graphs, a.output)["candidate_count"])
