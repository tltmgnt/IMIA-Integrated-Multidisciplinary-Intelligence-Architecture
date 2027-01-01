#!/usr/bin/env python3
"""Generate a bounded UEM-Ω domain x failure-mode x lifecycle ledger."""
from __future__ import annotations
import argparse
from pathlib import Path
from imia.uem_scenario_engine import UEMSearchLedger,generate_region,load_execution_matrix

def main()->int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-candidates",type=int,default=10000)
    parser.add_argument("--output",type=Path,default=Path("artifacts/uem-search-ledger.json"))
    args=parser.parse_args(); matrix=load_execution_matrix()
    axes={"domain":[x["id"] for x in matrix["domains"]],
          "failure_mode":[x["id"] for x in matrix["failure_modes"]],
          "lifecycle_phase":[x["id"] for x in matrix["lifecycle_phases"]]}
    region,candidates=generate_region(axes,max_candidates=args.max_candidates)
    ledger=UEMSearchLedger(); ledger.add_region(region,candidates); ledger.save(args.output)
    s=ledger.summary()
    print(f"UEM region={region['region_id']} enumerated={s['enumerated_candidate_count']}/{s['declared_candidate_count']} unenumerated={s['unenumerated_candidate_count']} status=UNEXPLORED")
    print(f"ledger={args.output}")
    return 0
if __name__=="__main__": raise SystemExit(main())
