"""Versioned, explicitly registered finite checks; no proof certification."""
from imia.candidate_finite_review import review_candidate
from imia.finite_evidence import make_evidence, verify_evidence


def _square_nonnegative(x):
    return x * x >= 0


def _true(x):
    return True


# Toy demonstration only. Never infer correspondence to a candidate from this registry.
REGISTRY = {"integer-square-nonnegative-v1": (_true, _square_nonnegative)}


def execute(candidate, manifest):
    """Execute a named registered predicate on a finite integer domain."""
    if set(manifest) != {"predicate", "candidate_id", "values", "limit"}:
        raise ValueError("unexpected manifest fields")
    if manifest["predicate"] not in REGISTRY:
        raise ValueError("unknown predicate")
    values = manifest["values"]
    if not isinstance(values, list) or any(type(v) is not int for v in values):
        raise ValueError("values must be a list of integers")
    if type(manifest["limit"]) is not int or manifest["limit"] < 1:
        raise ValueError("positive integer limit required")
    hypothesis, conclusion = REGISTRY[manifest["predicate"]]
    report = review_candidate(candidate, expected_id=manifest["candidate_id"],
                              domains=[values], hypothesis=hypothesis,
                              conclusion=conclusion, limit=manifest["limit"])
    report["manifest"] = dict(manifest, values=list(values))
    return make_evidence(report)


def replay(candidate, record):
    """Re-execute and compare content, not mathematical truth."""
    verified = verify_evidence(record)
    manifest = verified["report"].get("manifest")
    if not isinstance(manifest, dict):
        raise ValueError("missing replay manifest")
    fresh = execute(candidate, manifest)
    return {"matches": fresh == verified, "original_sha256": verified["sha256"],
            "replayed_sha256": fresh["sha256"], "proof_validity": "NOT_ASSESSED"}
