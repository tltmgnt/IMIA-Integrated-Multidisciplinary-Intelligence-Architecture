"""Prepare review packages; never certify proof validity."""
import hashlib
import json
from imia.proof_readiness import readiness


def build_handoff(items, candidates, alignments, assumptions, obligation_id,
                  candidate_id, evidence_record, proof_text, questions=()):
    """Build a deterministic package only for a review-ready candidate."""
    items, candidates = list(items), list(candidates)
    alignments, assumptions = list(alignments), list(assumptions)
    if not isinstance(proof_text, str) or not proof_text.strip():
        raise ValueError("candidate proof text required")
    try:
        questions = tuple(questions)
    except TypeError as exc:
        raise ValueError("review questions must be iterable") from exc
    if any(not isinstance(q, str) or not q.strip() for q in questions):
        raise ValueError("invalid review question")
    report = readiness(items, candidates, alignments, assumptions, obligation_id,
                       candidate_id, evidence_record)
    if report["decision"] != "READY_FOR_INDEPENDENT_REVIEW":
        raise ValueError("candidate is not ready for independent review")
    o = next(x for x in items if x.id == obligation_id)
    c = next(x for x in candidates if x.candidate_id == candidate_id)
    payload = {
        "schema": "imia.proof-handoff.v1",
        "obligation_id": obligation_id, "candidate_id": candidate_id,
        "problem_id": o.problem_id, "source_sha256": o.source_sha256,
        "obligation_statement": o.statement, "candidate_statement": c.statement,
        "candidate_proof": proof_text, "readiness": report,
        "evidence_record": evidence_record,
        "assumption_records": [
            {"id": a.id, "statement": a.statement,
             "dependencies": sorted(a.dependencies), "evidence": sorted(a.evidence),
             "reviewer": a.reviewer, "status": a.status}
            for a in sorted(assumptions, key=lambda a: a.id)
        ],
        "questions": sorted(questions),
        "review_instructions": [
            "Check source and statement fidelity.",
            "Independently verify each inference and all assumptions.",
            "Check evidence relevance and scope; replay is not proof.",
            "Record gaps, counterexamples and a reasoned review decision."
        ],
        "proof_validity": "NOT_ASSESSED"
    }
    # JSON round-trip detaches mutable caller-owned evidence from the package.
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return {"payload": json.loads(raw), "sha256": hashlib.sha256(raw.encode()).hexdigest()}


def verify_package(package):
    """Check package integrity only, not authenticity or mathematical validity."""
    if not isinstance(package, dict) or set(package) != {"payload", "sha256"}:
        raise ValueError("invalid package")
    if not isinstance(package["payload"], dict) or package["payload"].get("schema") != "imia.proof-handoff.v1":
        raise ValueError("unsupported package schema")
    raw = json.dumps(package["payload"], sort_keys=True, separators=(",", ":"), allow_nan=False)
    return {"matches": hashlib.sha256(raw.encode()).hexdigest() == package["sha256"],
            "proof_validity": "NOT_ASSESSED"}
