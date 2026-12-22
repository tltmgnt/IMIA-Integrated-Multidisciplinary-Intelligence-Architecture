"""Deterministic candidate intake; no theorem proving or semantic validation."""
from dataclasses import asdict
import hashlib
from imia.lemma_review import Review, validate_reviews


def generate_candidates(specifications: list[dict], strategies: list[dict]) -> list[Review]:
    """Convert explicitly supplied draft lemmas into review records."""
    graphs = {}
    nodes = {}
    for graph in strategies:
        pid = graph["problem_id"]
        if pid in graphs:
            raise ValueError("duplicate strategy")
        graphs[pid] = graph
        nodes[pid] = {n["id"] for n in graph["nodes"]}
    result = []
    seen = set()
    for spec in specifications:
        pid = spec["problem_id"]
        if pid in seen or pid not in graphs:
            raise ValueError("duplicate or unknown specification")
        seen.add(pid)
        graph = graphs[pid]
        if spec["source_sha256"] != graph["source_sha256"]:
            raise ValueError("source digest mismatch")
        if spec["status"] != "DRAFT" or graph["status"] != "DRAFT":
            raise ValueError("draft inputs required")
        root = graph["root"]
        if root not in nodes[pid]:
            raise ValueError("missing root")
        lemmas = spec.get("lemmas", [])
        if not isinstance(lemmas, (list, tuple)):
            raise ValueError("lemmas must be a sequence")
        for statement in lemmas:
            if not isinstance(statement, str) or not statement.strip():
                raise ValueError("empty lemma")
            statement = statement.strip()
            digest = hashlib.sha256((pid + "\0" + statement).encode()).hexdigest()
            result.append(Review("lemma-" + digest, pid, statement, root))
    validate_reviews(result, nodes)
    return sorted(result, key=lambda r: (r.problem_id, r.candidate_id))


def evaluate_candidate(review: Review) -> dict:
    """Report evidence presence, not truth or mathematical correctness."""
    return {"candidate_id": review.candidate_id, "problem_id": review.problem_id,
            "status": review.status, "evidence_count": len(review.evidence),
            "counterexample_count": len(review.counterexamples),
            "assessment": "REQUIRES_INDEPENDENT_REVIEW",
            "proof_validity": "NOT_ASSESSED"}
