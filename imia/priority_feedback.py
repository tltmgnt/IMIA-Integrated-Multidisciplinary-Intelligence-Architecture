"""Heuristic priority updates; outcomes do not establish scientific truth."""
from dataclasses import replace
from imia.adaptive_selection import Proposal


def update(proposal, outcome):
    """Adjust estimated gain using a bounded heuristic, not a probability."""
    if outcome not in {"SUPPORTED", "REFUTED", "INCONCLUSIVE"}:
        raise ValueError("only observed outcomes can update priorities")
    factor = {"SUPPORTED": 1.1, "REFUTED": 0.5, "INCONCLUSIVE": 0.9}[outcome]
    return replace(proposal, information_gain=proposal.information_gain * factor)
