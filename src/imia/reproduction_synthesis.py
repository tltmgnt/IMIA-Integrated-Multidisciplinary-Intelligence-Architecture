"""Reproduction-aware cross-campaign evidence synthesis."""
from __future__ import annotations
from pathlib import Path
from typing import Any
from .execution_envelope import verify_ledger

def build_reproduction_index(ledger_path: str | Path) -> dict[str, Any]:
    """Fail-closed index of persisted primary/reproduction execution pairs."""
    ledger = verify_ledger(ledger_path)
    if not ledger.get("valid"):
        return {"schema":"imia.reproduction-index.v1","ledger_valid":False,
                "ledger_record_count":ledger.get("record_count",0),
                "errors":list(ledger.get("errors",[])),"by_primary_run":{},
                "scientific_independence_established":False}
    records=[entry["record"] for entry in ledger["records"]]
    primaries={r["run_id"] for r in records if r.get("replay",{}).get("kind")=="NONE"}
    grouped={run_id:[] for run_id in primaries}
    for record in records:
        replay=record.get("replay",{}); parent=replay.get("replay_of")
        if replay.get("kind")!="NONE" and parent in grouped: grouped[parent].append(record)
    index={}
    for primary_id in sorted(primaries):
        attempts=sorted(grouped[primary_id],key=lambda r:r["run_id"])
        completed=[r for r in attempts if r.get("status")=="COMPLETED"]
        matches=[r for r in completed if isinstance(r.get("output"),dict)
                 and r["output"].get("comparison",{}).get("matches_primary") is True]
        mismatches=[r for r in completed if isinstance(r.get("output"),dict)
                    and r["output"].get("comparison",{}).get("matches_primary") is False]
        failures=[r for r in attempts if r.get("status")!="COMPLETED"]
        if not attempts: state="MISSING"
        elif (matches and (mismatches or failures)) or (mismatches and failures): state="MIXED_OUTCOMES"
        elif mismatches: state="OUTPUT_MISMATCH"
        elif failures: state="FAILED"
        elif matches: state="MATCHED_OUTPUT"
        else: state="FAILED"
        index[primary_id]={"state":state,"attempt_count":len(attempts),
            "matched_count":len(matches),"mismatch_count":len(mismatches),
            "failed_count":len(failures),"reproduction_run_ids":[r["run_id"] for r in attempts],
            "reproduction_kinds":sorted({r["replay"]["kind"] for r in attempts}),
            "scientific_independence_established":False}
    return {"schema":"imia.reproduction-index.v1","ledger_valid":True,
            "ledger_record_count":ledger["record_count"],"errors":[],
            "by_primary_run":index,"scientific_independence_established":False}

def assess_campaign_reproductions(campaign_run_ids: list[str] | tuple[str,...],
                                  reproduction_index: dict[str,Any]) -> dict[str,Any]:
    """Summarize reproduction coverage; never promote scientific claims."""
    if not reproduction_index.get("ledger_valid"):
        return {"state":"INVALID_LEDGER","runs":[],"scientific_independence_established":False}
    entries=reproduction_index.get("by_primary_run",{})
    runs=[]
    for run_id in sorted(set(campaign_run_ids)):
        item=entries.get(run_id,{"state":"MISSING","attempt_count":0,"matched_count":0,
            "mismatch_count":0,"failed_count":0,"reproduction_run_ids":[],"reproduction_kinds":[],
            "scientific_independence_established":False})
        runs.append({"run_id":run_id,**item})
    states={r["state"] for r in runs}
    if not states or states=={"MISSING"}: state="MISSING"
    elif states=={"MATCHED_OUTPUT"}: state="MATCHED_OUTPUT"
    elif states & {"OUTPUT_MISMATCH","MIXED_OUTCOMES"}: state="REVIEW_REQUIRED"
    elif "FAILED" in states: state="REPRODUCTION_FAILED_OR_INCOMPLETE"
    elif "MISSING" in states: state="PARTIAL"
    else: state="REVIEW_REQUIRED"
    return {"state":state,"runs":runs,"scientific_independence_established":False}
