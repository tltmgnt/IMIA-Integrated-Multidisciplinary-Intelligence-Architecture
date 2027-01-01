# UEM-Ω bounded scenario engine

The versioned execution matrix records 30 engineering domains, 25 failure
classes, 16 lifecycle phases, transition obligations, repair/evidence
eventualities, environmental dimensions and representative interactions.
It is mission-scoped, not a claim to enumerate every conceivable event.

The engine generates scenarios over caller-declared finite axes. It does not
replace E001-E160, the existing 140-scenario UEE matrix, ResearchEventStore,
CampaignEvidenceRegistry or TECT-X. IDs use UEM-SCN-/UEM-EXP- and never allocate
canonical event IDs or create coverage claims.

## Quick start

```bash
PYTHONPATH=src python scripts/generate_uem_search_plan.py --max-candidates 10000 --output artifacts/uem-search-ledger.json
```

The domain x failure x lifecycle product is 30 x 25 x 16 = 12,000.
A budget of 10,000 leaves 2,000 explicitly unenumerated. Enumerated candidates
start UNEXPLORED. Enumerating all 12,000 does not execute or verify them.

SEARCHED requires an outcome and evidence reference, and means investigated,
not passed. ELIMINATED requires a justified constraint or analysis.
UNRESOLVED records unsettled investigation. UNEXPLORED is not investigated.
EXPANDED records a new evidence-triggered region. REOPENED invalidates a prior
terminal disposition with new evidence. Sampling is never exhaustive search.

The append-only event ledger is SHA-256 hash chained and snapshots are
digest-protected. Writes use a same-directory temporary file, fsync and atomic
replace. Hashes detect modification; they do not authenticate an author or
prove evidence truth. Existing event, evidence and governance stores remain
authoritative.


## UPAE-Ω and TGA-Ω integration

`build_upae_certificate` creates a recomputable accounting certificate for a declared finite search region, including the unenumerated remainder and candidate status counts. `verify_upae_certificate` recomputes it. The certificate is limited to enumeration accounting and is not a proof of scenario correctness.

`imia.uem_tga_adapter.to_tga_topology_state` projects region/candidate nodes, containment edges, enumeration constraints, search dispositions and evidence references into the existing `TopologyState` contract. TGA graph comparison remains descriptive and does not infer causality or verify evidence authenticity.
