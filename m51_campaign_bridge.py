"""M51 bridge: schedule scoped M50 probes, not theorem proofs."""
from m51_governed_research import Candidate, ResearchState
from imia.six_campaign_cycle import IDS, probe, digest


def seed(state):
    """Queue one bounded observation per campaign; safe to call once per state."""
    for pid in IDS:
        state.enqueue(Candidate(pid, "m50-probe", 1))


def evaluate(candidate):
    """Run the repository's finite probe and preserve its scope in the record."""
    if candidate.method != "m50-probe" or candidate.id not in IDS:
        raise ValueError("unsupported candidate")
    observation = probe(candidate.id)
    return {
        "status": "supported" if observation["check"] else "rejected",
        "evidence_ref": "sha256:" + digest(observation),
        "observation": observation,
        "claim_scope": "finite probe only",
        "solution_claim": False,
        "independent_reproduction": "NOT_RUN",
        "formal_proof": "NOT_RUN",
        "assurance": "BLOCKED",
    }


def new_state():
    state = ResearchState()
    seed(state)
    return state
