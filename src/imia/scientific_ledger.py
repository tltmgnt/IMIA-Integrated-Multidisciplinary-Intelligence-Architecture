"""Portable run-scoped scientific audit bundles; single-writer prototype."""
from dataclasses import asdict
import json
from pathlib import Path
from imia.agent_runtime import Proposal, RunResult
from imia.evidence import EvidenceRecord
from imia.review_gate import ReviewDecision
from imia.integrated_workflow import integrate, record_reproduction, ReproductionRecord


def _id(value):
    if not isinstance(value, str) or not value.strip() or "/" in value:
        raise ValueError("run ID must be nonempty and contain no slash")
    return value


def claim_key(run_id, index):
    _id(run_id)
    if type(index) is not int or index < 0:
        raise ValueError("invalid proposal index")
    return f"{run_id}/proposal-{index}"


def build_bundle(run_id, run, evidence, reviews, actor, reproductions=()):
    """Validate and return a JSON-compatible bundle and reconstructed controller."""
    _id(run_id)
    evidence, reviews, reproductions = tuple(evidence), tuple(reviews), tuple(reproductions)
    controller = integrate(run, evidence, reviews, actor)
    seen = set()
    for record in reproductions:
        if record.record_id in seen:
            raise ValueError("duplicate reproduction ID")
        seen.add(record.record_id)
        record_reproduction(controller, record, {e.evidence_id for e in evidence})
    bundle = {"schema_version": 1, "run_id": run_id, "run": asdict(run),
              "evidence": [asdict(e) for e in evidence],
              "reviews": [asdict(r) for r in reviews], "actor": actor,
              "reproductions": [asdict(r) for r in reproductions],
              "events": [asdict(e) for e in controller.history()]}
    # Normalize tuples and reject non-JSON metadata before returning.
    return json.loads(json.dumps(bundle, allow_nan=False)), controller


def replay_bundle(bundle):
    """Rebuild from inputs and compare event history, rejecting inconsistent bundles."""
    if bundle.get("schema_version") != 1:
        raise ValueError("unsupported schema version")
    raw = bundle["run"]
    run = RunResult(tuple(Proposal(p["role"], p["statement"], tuple(p["evidence_ids"]),
                                   p["status"]) for p in raw["proposals"]),
                    raw["completed"], raw.get("error"))
    evidence = tuple(EvidenceRecord(**e) for e in bundle["evidence"])
    reviews = tuple(ReviewDecision(r["proposal_index"], r["reviewer"], r["rationale"],
                                   tuple(r["evidence_refs"]), r["supports"])
                    for r in bundle["reviews"])
    reproductions = tuple(ReproductionRecord(r["record_id"], r["claim_id"],
                           r["investigator"], r["method"], tuple(r["evidence_ids"]),
                           r["outcome"]) for r in bundle["reproductions"])
    rebuilt, controller = build_bundle(bundle["run_id"], run, evidence, reviews,
                                       bundle["actor"], reproductions)
    if rebuilt != bundle:
        raise ValueError("bundle differs from replay")
    return controller


def save_bundle(path, bundle):
    replay_bundle(bundle)
    Path(path).write_text(json.dumps(bundle, indent=2, sort_keys=True, allow_nan=False),
                          encoding="utf-8")


def load_bundle(path):
    bundle = json.loads(Path(path).read_text(encoding="utf-8"))
    return bundle, replay_bundle(bundle)
