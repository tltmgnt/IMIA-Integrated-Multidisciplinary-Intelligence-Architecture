"""Connect retained source fingerprints to replayed claim audits.

Caller supplies observations; missing or changed sources require review, not
automatic rejection. This is not source authentication or a signed audit.
"""
from dataclasses import asdict
from imia.assessment_audit import replay_audit
from imia.evidence import EvidenceRecord
from imia.source_integrity import fingerprint, verify


def capture_baseline(bundle, contents):
    """Capture fingerprints for every audit record from caller-supplied bytes."""
    replay_audit(bundle)
    records = [EvidenceRecord(**r) for r in bundle["records"]]
    ids = [r.evidence_id for r in records]
    if len(set(ids)) != len(ids) or set(contents) != set(ids):
        raise ValueError("contents must cover exactly the audit evidence")
    return {r.evidence_id: fingerprint(r, contents[r.evidence_id]) for r in records}


def check_integrity(bundle, baseline, observations):
    """Return per-record outcomes; observations map IDs to (record, bytes).

    Missing observations are explicit. Unknown IDs and invalid baselines fail
    closed. A baseline must be retained independently by the caller.
    """
    replay_audit(bundle)
    records = [EvidenceRecord(**r) for r in bundle["records"]]
    ids = {r.evidence_id for r in records}
    if len(ids) != len(records) or set(baseline) != ids:
        raise ValueError("baseline must cover exactly the audit evidence")
    if not set(observations) <= ids:
        raise ValueError("unknown observation")
    results = {}
    for r in records:
        fp = baseline[r.evidence_id]
        # Validate the fingerprint and bind it to the audited metadata.
        if (fp.evidence_id != r.evidence_id or fp.source_id != r.source_id
                or fp.metadata_digest != r.digest()):
            raise ValueError("baseline does not match audit metadata")
        verify(r, b"", fp)  # validate fingerprint even when observation is missing
        if r.evidence_id not in observations:
            results[r.evidence_id] = "missing"
        else:
            observed, content = observations[r.evidence_id]
            results[r.evidence_id] = verify(observed, content, fp)
    return results


def reopen_if_changed(bundle, baseline, observations, actor):
    """Replay the audit and reopen a supported claim if any source needs review.

    Returns a new controller and a report; the original bundle is unchanged.
    Other statuses are reported without an automatic transition.
    """
    if not isinstance(actor, str) or not actor.strip():
        raise ValueError("actor required")
    results = check_integrity(bundle, baseline, observations)
    controller = replay_audit(bundle)
    claim_id = bundle["claim_id"]
    affected = sorted(k for k, v in results.items() if v != "match")
    reopened = False
    if affected and controller.claim(claim_id)["status"] in {"supported", "reproduced"}:
        controller.transition(claim_id, "under_review", actor,
                              "Source integrity requires renewed review", affected)
        reopened = True
    return controller, {"claim_id": claim_id, "outcomes": results,
                        "affected_evidence": affected, "reopened": reopened}
