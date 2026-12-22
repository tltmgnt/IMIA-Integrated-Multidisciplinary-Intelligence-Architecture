"""Link source catalog metadata to existing candidate reviews without promotion."""
from dataclasses import asdict
from imia.lemma_candidates import generate_candidates
from imia.source_lemma_catalog import build_catalog


def link_catalog(entries, sources, specifications, strategies):
    """Require catalog statements to exist in the source-matched draft ledger."""
    catalog = build_catalog(entries, sources)
    reviews = generate_candidates(specifications, strategies)
    by_id = {r.candidate_id: r for r in reviews}
    specs = {s["problem_id"]: s for s in specifications}
    linked = []
    for row in catalog["candidates"]:
        cid = row["candidate_id"]
        review = by_id.get(cid)
        if review is None or review.problem_id != row["problem_id"] or review.statement != row["statement"]:
            raise ValueError("catalog candidate missing or mismatched in ledger")
        if specs[review.problem_id]["source_sha256"] != row["source_sha256"]:
            raise ValueError("catalog and ledger source mismatch")
        linked.append({"review": asdict(review), "catalog": row})
    linked_ids = {item["review"]["candidate_id"] for item in linked}
    return {"schema": "imia.catalog-ledger.v1", "linked": linked,
            "unlinked_candidate_ids": sorted(set(by_id) - linked_ids),
            "proof_validity": "NOT_ASSESSED"}
