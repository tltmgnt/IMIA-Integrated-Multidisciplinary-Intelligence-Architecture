"""Bounded multi-cycle research prototype; no automatic assurance promotion."""
from dataclasses import replace
from imia.evidence_feedback import Trial, run
from imia.priority_feedback import update


def cycles(trials, budget, max_cycles, probe):
    """Run bounded rounds with heuristic feedback and a shared budget.

    Probe is caller supplied. Results are in-memory observations, not
    independently reproduced evidence or theorem certificates.
    """
    if type(budget) is not int or budget < 0:
        raise ValueError("nonnegative integer budget required")
    if type(max_cycles) is not int or max_cycles < 1:
        raise ValueError("positive integer cycle limit required")
    current = list(trials)
    remaining = budget
    history = []
    reason = "CYCLE_LIMIT"
    for index in range(max_cycles):
        if remaining == 0:
            reason = "BUDGET_EXHAUSTED"
            break
        result = run(current, remaining, probe)
        history.append({"cycle": index + 1, "result": result})
        remaining -= result["spent"]
        outcomes = {r["id"]: r["outcome"] for r in result["results"]}
        if not result["spent"]:
            reason = "NO_ELIGIBLE_WORK"
            break
        current = [
            replace(t, proposal=update(t.proposal, outcomes[t.proposal.identifier]))
            if outcomes.get(t.proposal.identifier) in
            {"SUPPORTED", "REFUTED", "INCONCLUSIVE"} else t
            for t in current
        ]
    if remaining == 0:
        reason = "BUDGET_EXHAUSTED"
    return {"history": history, "remaining": remaining, "stop": reason,
            "proposals": current, "assurance": "BLOCKED"}
