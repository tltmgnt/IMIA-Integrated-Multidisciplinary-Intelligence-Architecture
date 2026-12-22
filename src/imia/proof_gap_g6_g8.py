"""Topological proof-gap analysis for G6–G8.

Evidence records are inputs, not independently authenticated proof certificates.
This module never establishes a theorem or changes a discharge registry.
"""
from dataclasses import dataclass, asdict
import json

GAPS = {
    "G6": "general proof construction",
    "G7": "full-domain justification",
    "G8": "cross-theory translation",
}


@dataclass(frozen=True)
class Obligation:
    id: str
    gap: str
    statement: str
    requires: tuple = ()
    evidence: tuple = ()
    review: str = "UNREVIEWED"
    domain: str = "unspecified"
    source_theory: str = ""
    target_theory: str = ""


def analyze(obligations):
    """Analyze a dependency DAG; edges point from an obligation to prerequisites.

    REVIEWED means an external reviewer has supplied evidence. It is not a
    proof checker result. A missing dependency or cycle is never treated as closed.
    """
    nodes = {}
    for n in obligations:
        if not isinstance(n.id, str) or not n.id.strip() or n.id in nodes:
            raise ValueError("missing or duplicate obligation id")
        if n.gap not in GAPS or not n.statement.strip():
            raise ValueError("invalid gap or statement")
        if n.review not in ("UNREVIEWED", "REVIEWED", "REJECTED"):
            raise ValueError("invalid review status")
        if any(not isinstance(x, str) or not x.strip() for x in n.requires + n.evidence):
            raise ValueError("invalid dependency or evidence reference")
        nodes[n.id] = n

    blockers = {}
    for key, n in nodes.items():
        reasons = []
        if n.review != "REVIEWED" or not n.evidence:
            reasons.append("missing_reviewed_evidence")
        if n.domain == "unspecified" or not n.domain.strip():
            reasons.append("unspecified_domain")
        if n.gap == "G8" and (not n.source_theory.strip() or not n.target_theory.strip()):
            reasons.append("missing_theory_mapping")
        blockers[key] = reasons

    # Iterative reachability also identifies cycles without recursion limits.
    results = {}
    for key in sorted(nodes):
        seen, pending, missing = set(), list(nodes[key].requires), set()
        while pending:
            p = pending.pop()
            if p not in nodes:
                missing.add(p)
            elif p not in seen:
                seen.add(p)
                pending.extend(nodes[p].requires)
        cycle = key in seen
        unresolved = sorted(p for p in seen | {key} if blockers[p])
        results[key] = {
            "gap": nodes[key].gap,
            "local_blockers": blockers[key],
            "unresolved": unresolved,
            "missing": sorted(missing),
            "cycle": cycle,
            "review_closure": not (unresolved or missing or cycle),
        }
    return {
        "schema": "imia.proof-gap.g6-g8.v1",
        "scope": "G6-G8",
        "obligations": {k: asdict(nodes[k]) for k in sorted(nodes)},
        "results": results,
        "gap_summary": {
            gap: {"total": sum(n.gap == gap for n in nodes.values()),
                  "review_closed": sum(nodes[k].gap == gap and r["review_closure"]
                                       for k, r in results.items())}
            for gap in GAPS
        },
        "theorem_established": False,
        "limitations": ["Review closure is not proof validation.",
                        "Evidence references and reviewer status are not authenticated.",
                        "Only declared obligations are analyzed."],
    }


def demo():
    """Illustrative finite-to-general bridge; deliberately unresolved."""
    return [
        Obligation("G7-domain", "G7", "Justify extension from finite checks to all integers",
                   domain="integers"),
        Obligation("G8-bridge", "G8", "Prove translation preserves the required property",
                   requires=("G7-domain",), domain="integers",
                   source_theory="finite computation", target_theory="integer arithmetic"),
        Obligation("G6-proof", "G6", "Construct a general proof of the target identity",
                   requires=("G8-bridge",), domain="integers"),
    ]


if __name__ == "__main__":
    print(json.dumps(analyze(demo()), indent=2, sort_keys=True))
