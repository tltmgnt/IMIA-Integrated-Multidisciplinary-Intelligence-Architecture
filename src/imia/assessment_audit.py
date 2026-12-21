"""Replayable single-claim assessment audit, not a signed attestation."""
from dataclasses import asdict
import json
from pathlib import Path
from imia.evidence import EvidenceRecord
from imia.evidence_assessment import Assessment
from imia.governed_evidence import record_assessment
from imia.tect_controller import Controller


def build_audit(claim_id, statement, author, records, assessments,
                decision, reviewer, rationale):
    """Build a fresh controller and capture inputs and derived results."""
    records, assessments = list(records), list(assessments)
    controller = Controller()
    controller.propose(claim_id, statement, author)
    controller.transition(claim_id, "under_review", reviewer, "Begin review")
    result = record_assessment(controller, claim_id, author, records, assessments,
                               decision, reviewer, rationale)
    bundle = {"schema_version": 1, "claim_id": claim_id, "statement": statement,
              "author": author, "records": [asdict(e) for e in records],
              "assessments": [asdict(a) for a in assessments], "decision": decision,
              "reviewer": reviewer, "rationale": rationale, "result": asdict(result),
              "events": [asdict(e) for e in controller.history()]}
    return json.loads(json.dumps(bundle, allow_nan=False)), controller


def replay_audit(bundle):
    """Recompute and compare the entire bundle; not a tamper-proof signature."""
    if bundle.get("schema_version") != 1:
        raise ValueError("unsupported audit schema")
    rebuilt, controller = build_audit(
        bundle["claim_id"], bundle["statement"], bundle["author"],
        [EvidenceRecord(**e) for e in bundle["records"]],
        [Assessment(**a) for a in bundle["assessments"]],
        bundle["decision"], bundle["reviewer"], bundle["rationale"])
    if rebuilt != bundle:
        raise ValueError("audit differs from replay")
    return controller


def save_audit(path, bundle):
    replay_audit(bundle)
    Path(path).write_text(json.dumps(bundle, indent=2, sort_keys=True, allow_nan=False),
                          encoding="utf-8")


def load_audit(path):
    bundle = json.loads(Path(path).read_text(encoding="utf-8"))
    return bundle, replay_audit(bundle)
