"""Policy-based reproduction gate. Inputs are attestations, not authenticated facts."""
from dataclasses import dataclass
from typing import FrozenSet, Tuple

@dataclass(frozen=True)
class Reproduction:
    claim_id: str
    version: str
    researcher: str
    institution: str
    evidence: Tuple[str, ...]
    protocol: str
    result: str  # MATCH, MISMATCH, INCONCLUSIVE

@dataclass(frozen=True)
class Decision:
    accepted: bool
    reasons: Tuple[str, ...]


def assess(*, claim_id: str, version: str, author: str, institution: str,
           evidence: Tuple[str, ...], reproductions: Tuple[Reproduction, ...],
           pending_tasks: FrozenSet[str], min_independent: int = 1) -> Decision:
    """Require distinct researcher and institution; count distinct institutions.

    Identity strings and references must be verified by the caller. Pending tasks
    must be the authoritative set for this claim, including propagated tasks.
    """
    if min_independent < 1:
        raise ValueError('min_independent must be positive')
    reasons = []
    if not all(isinstance(x, str) and x.strip() for x in (claim_id, version, author, institution)):
        reasons.append('missing claim identity or provenance')
    if not evidence or not all(isinstance(x, str) and x.strip() for x in evidence):
        reasons.append('missing claim evidence')
    if pending_tasks:
        reasons.append('unresolved revalidation tasks')
    qualifying = set()
    for r in reproductions:
        if (r.claim_id == claim_id and r.version == version and
            r.researcher.strip() and r.institution.strip() and
            r.researcher != author and r.institution != institution and
            r.protocol.strip() and r.evidence and
            all(isinstance(x, str) and x.strip() for x in r.evidence) and r.result == 'MATCH'):
            qualifying.add(r.institution)
    if len(qualifying) < min_independent:
        reasons.append('insufficient independent matching reproductions')
    return Decision(not reasons, tuple(reasons))
