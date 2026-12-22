"""Select explicit, bounded evidence checks; never infer proof discharge."""
from dataclasses import dataclass
from imia.proof_obligations import validate_registry
from imia.obligation_orchestration import orchestrate
from imia.unified_evidence_registry import SERIES_CHECK


@dataclass(frozen=True)
class Requirement:
    check: str
    candidate_statement: str


def select(items, candidates, requirements, manifests):
    """Select exactly one matching manifest per obligation, or report why not.

    requirements maps obligation IDs to explicit check and statement metadata.
    Manifests are supplied by the caller; matching is not semantic validation.
    """
    validate_registry(items)
    obligations = {item.id: item for item in items}
    if set(requirements) - set(obligations):
        raise ValueError("unknown obligation requirement")
    reviews = {}
    for candidate in candidates:
        if candidate.candidate_id in reviews:
            raise ValueError("duplicate candidate")
        reviews[candidate.candidate_id] = candidate
    supported = {SERIES_CHECK, "finite-predicate-v1"}
    for req in requirements.values():
        if not isinstance(req, Requirement) or req.check not in supported or not req.candidate_statement.strip():
            raise ValueError("invalid requirement")
    for manifest in manifests:
        if not isinstance(manifest, dict) or manifest.get("candidate_id") not in reviews:
            raise ValueError("unknown manifest candidate")
        if manifest.get("check") not in supported:
            raise ValueError("unknown manifest check")
    assignments, decisions = {}, []
    for oid in sorted(obligations):
        req = requirements.get(oid)
        matches = []
        if req is not None:
            for manifest in manifests:
                candidate = reviews[manifest["candidate_id"]]
                if (candidate.problem_id == obligations[oid].problem_id
                        and candidate.statement == req.candidate_statement
                        and manifest["check"] == req.check):
                    matches.append((candidate.candidate_id, manifest)
                    )
        if len(matches) == 1:
            assignments[oid] = matches[0]
            disposition = "SELECTED"
        elif len(matches) > 1:
            disposition = "AMBIGUOUS"
        else:
            disposition = "NO_REQUIREMENT" if req is None else "NO_MATCH"
        decisions.append({"obligation_id": oid, "disposition": disposition,
                          "match_count": len(matches)})
    return assignments, decisions


def run(items, candidates, requirements, manifests):
    """Select checks and run the existing evidence orchestration."""
    assignments, decisions = select(items, candidates, requirements, manifests)
    return {"schema": "imia.obligation-selection.v1", "selection": decisions,
            "orchestration": orchestrate(items, candidates, assignments),
            "proof_validity": "NOT_ASSESSED"}
