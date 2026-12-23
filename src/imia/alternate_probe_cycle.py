"""Cycle-level alternate-observable checks. No external independence is asserted."""
from imia.campaign_evidence_registry import CAMPAIGN_IDS, canonical_digest
from imia.independent_probes import compare_dossier


def compare_cycle(cycle, *, abs_tol=1e-9, rel_tol=1e-9):
    if cycle.get("schema") != "imia.six-domain-probe-cycle.v1":
        raise ValueError("unsupported cycle schema")
    payload = {k:v for k,v in cycle.items() if k != "cycle_digest"}
    if canonical_digest(payload) != cycle.get("cycle_digest"):
        raise ValueError("cycle digest mismatch")
    dossiers = cycle.get("dossiers", [])
    if len(dossiers) != len(CAMPAIGN_IDS) or {d["campaign_id"] for d in dossiers} != set(CAMPAIGN_IDS):
        raise ValueError("exactly six distinct campaigns required")
    checks = [compare_dossier(d, abs_tol=abs_tol, rel_tol=rel_tol) for d in dossiers]
    result = {"schema":"imia.alternate-probe-comparison.v1",
              "cycle_id":cycle["cycle_id"], "cycle_digest":cycle["cycle_digest"],
              "checks":checks, "checks_executed":len(checks),
              "selected_observable_matches":sum(c["status"]=="MATCH_SELECTED_OBSERVABLES" for c in checks),
              "independent_operator_verified":False,
              "scientific_discovery_claim":False, "solution_claim":False, "theorem_verified":False}
    result["comparison_digest"] = canonical_digest(result)
    return result
