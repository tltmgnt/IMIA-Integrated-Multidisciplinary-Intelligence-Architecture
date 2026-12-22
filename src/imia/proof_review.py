"""Record independent review decisions; not a proof checker."""
from imia.proof_handoff import verify_package


def record_review(package, *, reviewer, author, decision, rationale,
                  objections=(), evidence=()):
    """Return a detached review record bound to the exact handoff digest.

    Identities and evidence are caller assertions, not authenticated here.
    ACCEPTED means reviewer acceptance, not a machine-checked proof.
    """
    if not verify_package(package)["matches"]:
        raise ValueError("handoff digest mismatch")
    for value in (reviewer, author, rationale):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("reviewer, author and rationale required")
    if reviewer.strip().casefold() == author.strip().casefold():
        raise ValueError("independent reviewer required")
    if decision not in {"ACCEPTED", "REJECTED", "FURTHER_TESTING"}:
        raise ValueError("invalid review decision")
    if isinstance(objections, str) or isinstance(evidence, str):
        raise ValueError("objections and evidence must be sequences")
    objections, evidence = list(objections), list(evidence)
    if any(not isinstance(x, str) or not x.strip() for x in objections + evidence):
        raise ValueError("invalid objection or evidence reference")
    if decision == "ACCEPTED" and (objections or not evidence):
        raise ValueError("acceptance requires evidence and no unresolved objections")
    if decision != "ACCEPTED" and not objections:
        raise ValueError("non-acceptance requires a reasoned objection")
    return {"schema": "imia.proof-review.v1", "handoff_sha256": package["sha256"],
            "reviewer": reviewer.strip(), "author": author.strip(),
            "decision": decision, "rationale": rationale.strip(),
            "objections": objections, "evidence": evidence,
            "proof_validity": "NOT_ASSESSED"}


def review_applies(package, review):
    """Check binding and integrity, not reviewer authenticity or proof validity."""
    return (verify_package(package)["matches"]
            and isinstance(review, dict)
            and review.get("schema") == "imia.proof-review.v1"
            and review.get("handoff_sha256") == package["sha256"])
