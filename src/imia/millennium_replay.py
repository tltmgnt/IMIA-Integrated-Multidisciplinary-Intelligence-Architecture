"""Replay explicitly supplied finite manifests against candidate records."""
from imia.lemma_review import Review
from imia.replayable_checks import execute, replay


def build_replay(candidates, manifests):
    """Produce a report; never promote candidates or assert proof validity."""
    by_id = {}
    for row in candidates:
        cid = row["candidate_id"]
        if cid in by_id:
            raise ValueError("duplicate candidate ID")
        by_id[cid] = Review(**row)
    seen = set()
    results = []
    for manifest in manifests:
        cid = manifest["candidate_id"]
        if cid in seen or cid not in by_id:
            raise ValueError("duplicate or unknown candidate")
        seen.add(cid)
        record = execute(by_id[cid], manifest)
        comparison = replay(by_id[cid], record)
        results.append({"candidate_id": cid, "evidence": record,
                        "replay": comparison})
    return {"schema": "imia.millennium.replay.v1",
            "candidate_count": len(by_id), "check_count": len(results),
            "unchecked_candidate_ids": sorted(set(by_id) - seen),
            "proof_validity": "NOT_ASSESSED",
            "results": sorted(results, key=lambda r: r["candidate_id"])}
