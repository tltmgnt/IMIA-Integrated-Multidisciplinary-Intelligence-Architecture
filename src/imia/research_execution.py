"""Bounded proposal execution and structural assurance benchmark."""
from dataclasses import asdict
from imia.agent_runtime import run_research
from imia.scientific_ledger import build_bundle, replay_bundle


def execute(provider, question, run_id, evidence=(), reviews=(), actor="runtime"):
    """Run proposals and, on completion, build and replay a reviewed ledger.

    Reviews are caller supplied; no review is inferred from model output.
    A failed run retains partial proposals but produces no accepted ledger.
    """
    evidence, reviews = tuple(evidence), tuple(reviews)
    run = run_research(provider, question, tuple(e.evidence_id for e in evidence))
    if not run.completed:
        return {"completed": False, "run": asdict(run), "bundle": None}
    bundle, _ = build_bundle(run_id, run, evidence, reviews, actor)
    replay_bundle(bundle)
    return {"completed": True, "run": asdict(run), "bundle": bundle}


def benchmark(provider):
    """Measure structural completion on a fixed small task suite, not truth."""
    from imia.agent_runtime import ROLES
    cases = ("Explain why the sum of two even integers is even.",
             "Propose a counterexample to the claim all primes are odd.",
             "Identify assumptions in a linear growth model.")
    results = []
    for i, question in enumerate(cases):
        try:
            result = execute(provider, question, f"benchmark-{i}")
            bundle = result["bundle"]
            results.append({"case": i, "completed": result["completed"],
                            "proposal_count": len(result["run"]["proposals"]),
                            "expected_proposals": len(ROLES),
                            "replay_consistent": bundle is not None,
                            "error": result["run"]["error"]})
        except Exception as exc:
            results.append({"case": i, "completed": False, "proposal_count": 0,
                            "expected_proposals": len(ROLES),
                            "replay_consistent": False, "error": type(exc).__name__})
    return {"cases": results, "completion_rate": sum(r["completed"] for r in results) / len(results),
            "replay_rate": sum(r["replay_consistent"] for r in results) / len(results),
            "scope": "Structural execution only; not scientific correctness."}
