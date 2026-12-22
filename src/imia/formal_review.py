"""Formal review gate for bounded identity obligations.

Local execution records and database are trusted, not authenticated.
"""
from imia.lean_identity import validate_export
from imia.lean_discharge import history
from imia.discovery_review import handoff


def assess(report, certificate, artifact, database):
    """Require exact discovery, certificate, export and latest execution binding."""
    from imia.identity_certificate import from_discovery
    candidate = certificate["payload"]["rhs"]
    bound = from_discovery(report, candidate)
    if bound["certificate"] != certificate or not validate_export(certificate, artifact):
        raise ValueError("mismatched certificate or export")
    runs = history(database, certificate)
    latest = runs[-1] if runs else None
    if latest is None:
        status = "PENDING"
    elif latest["payload"].get("artifact_sha256") != artifact["sha256"]:
        status = "MISMATCH"
    elif latest["payload"].get("status") == "CHECKED":
        status = "CHECKED_LOCAL"
    else:
        status = "UNRESOLVED"
    return {"handoff_sha256": handoff(report)["sha256"],
            "certificate_sha256": certificate["sha256"],
            "artifact_sha256": artifact["sha256"],
            "execution_sha256": latest["sha256"] if latest else None,
            "status": status, "scope": "coefficient_list_equality",
            "formal_theorem_certified": False, "millennium_solution": False}


def record_review(registry, report, certificate, artifact, database, review):
    """Require matching local execution for acceptance; never certify a theorem."""
    from imia.discovery_review import record
    result = assess(report, certificate, artifact, database)
    if review.get("decision") == "ACCEPTED":
        if result["status"] != "CHECKED_LOCAL":
            raise ValueError("matching successful local Lean execution required")
        if result["execution_sha256"] not in review.get("evidence", ()):
            raise ValueError("execution fingerprint must be cited")
    return record(registry, report, review)
