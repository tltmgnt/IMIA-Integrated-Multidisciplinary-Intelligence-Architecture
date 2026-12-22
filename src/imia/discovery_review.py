"""Bridge bounded discovery to the review protocol without certifying proofs."""
from imia.bounded_discovery import ReviewRegistry
from imia.discovery_workflow import replay
from imia.bounded_discovery import digest


def handoff(report):
    """Package a replayable discovery report for review, not proof acceptance."""
    if not replay(report):
        raise ValueError("discovery report failed replay")
    payload = {
        "schema": "imia.proof-handoff.v1",
        "obligation_id": "bounded-polynomial-identity",
        "candidate_id": report["sha256"],
        "candidate_proof": "Exact coefficient comparison in Z[x]",
        "discovery_report": report,
        "proof_validity": "NOT_ASSESSED",
    }
    # Detach mutable input before computing the fingerprint.
    import json
    payload = json.loads(json.dumps(payload, allow_nan=False))
    return {"payload": payload, "sha256": digest(payload)}


def status(registry, report):
    """Report review state for this exact replayed artifact only."""
    package = handoff(report)
    return {"handoff_sha256": package["sha256"],
            "review_state": registry.state(package),
            "discovery_status": report["payload"]["status"],
            "proof_validity": "NOT_ASSESSED",
            "millennium_solution": False}


def record(registry, report, review):
    """Append a validated review only for the current report fingerprint."""
    if review.get("decision") == "ACCEPTED" and report["payload"]["status"] != "VERIFIED_IDENTITY":
        raise ValueError("unresolved discovery cannot be accepted")
    return registry.append(handoff(report), review)
