"""Attach reproducible zeta-series calculations to a linked draft lemma."""
from imia.catalog_ledger import link_catalog
from imia.rh_series_evidence import make_series_evidence, replay_series_evidence

# Exact statement matching deliberately avoids claiming semantic equivalence.
SERIES_STATEMENT = (
    "For integers k >= 2 and n >= 1, the tail of sum(j^(-k), j=1..infinity) "
    "after n terms lies between (n+1)^(1-k)/(k-1) and n^(1-k)/(k-1)."
)


def build_series_ledger(entries, sources, specifications, strategies, candidate_id, k, n):
    """Build a linked ledger and attach one finite calculation, without promotion."""
    ledger = link_catalog(entries, sources, specifications, strategies)
    matches = [item for item in ledger["linked"]
               if item["review"]["candidate_id"] == candidate_id]
    if len(matches) != 1:
        raise ValueError("candidate must be linked to source catalog")
    item = matches[0]
    if item["review"]["statement"] != SERIES_STATEMENT:
        raise ValueError("candidate statement is not the registered series bound")
    evidence = make_series_evidence(candidate_id, k, n)
    replay = replay_series_evidence(evidence, candidate_id)
    return {"schema": "imia.rh.series-ledger.v1", "ledger": ledger,
            "candidate_id": candidate_id, "source_sha256": item["catalog"]["source_sha256"],
            "evidence": evidence, "replay": replay, "proof_validity": "NOT_ASSESSED"}


def replay_series_ledger(report, entries, sources, specifications, strategies):
    """Rebuild from independently supplied inputs and compare the complete report."""
    if report.get("schema") != "imia.rh.series-ledger.v1":
        raise ValueError("unknown report schema")
    result = report["evidence"]["payload"]["result"]
    fresh = build_series_ledger(entries, sources, specifications, strategies,
                                report["candidate_id"], result["k"], result["n"])
    return {"matches": fresh == report, "proof_validity": "NOT_ASSESSED"}
