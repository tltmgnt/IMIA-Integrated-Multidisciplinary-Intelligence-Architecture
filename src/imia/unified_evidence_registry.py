"""Dispatch versioned mathematical checks without certifying proof validity."""
from imia import replayable_checks
from imia.rh_ledger_evidence import SERIES_STATEMENT
from imia.rh_series_evidence import make_series_evidence, replay_series_evidence

SERIES_CHECK = "zeta-integer-tail-v1"
SCHEMA = "imia.unified-evidence.v1"


def execute(candidate, manifest):
    """Execute an explicitly named check against an identified review."""
    if not isinstance(manifest, dict) or manifest.get("candidate_id") != candidate.candidate_id:
        raise ValueError("candidate identity mismatch")
    kind = manifest.get("check")
    if kind == SERIES_CHECK:
        if set(manifest) != {"check", "candidate_id", "k", "n"}:
            raise ValueError("unexpected series manifest fields")
        if candidate.statement != SERIES_STATEMENT:
            raise ValueError("candidate statement mismatch")
        if candidate.status not in {"PROPOSED", "UNDER_REVIEW", "REJECTED", "INCONCLUSIVE"}:
            raise ValueError("unsupported candidate status")
        evidence = make_series_evidence(candidate.candidate_id, manifest["k"], manifest["n"])
    elif kind == "finite-predicate-v1":
        if set(manifest) != {"check", "candidate_id", "predicate", "values", "limit"}:
            raise ValueError("unexpected finite manifest fields")
        inner = {k: v for k, v in manifest.items() if k != "check"}
        evidence = replayable_checks.execute(candidate, inner)
    else:
        raise ValueError("unknown check")
    return {"schema": SCHEMA, "check": kind, "candidate_id": candidate.candidate_id,
            "problem_id": candidate.problem_id, "statement": candidate.statement,
            "review_status": candidate.status, "manifest": dict(manifest),
            "evidence": evidence, "proof_validity": "NOT_ASSESSED"}


def replay(candidate, record):
    """Recompute the full envelope and compare; no review status is changed."""
    if not isinstance(record, dict) or record.get("schema") != SCHEMA:
        raise ValueError("unsupported evidence schema")
    if record.get("candidate_id") != candidate.candidate_id:
        raise ValueError("candidate identity mismatch")
    fresh = execute(candidate, record.get("manifest"))
    return {"matches": fresh == record, "proof_validity": "NOT_ASSESSED",
            "semantic_alignment": "REQUIRES_INDEPENDENT_REVIEW"}
