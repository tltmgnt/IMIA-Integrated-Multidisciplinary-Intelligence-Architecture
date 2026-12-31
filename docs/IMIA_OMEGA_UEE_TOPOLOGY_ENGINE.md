# IMIA Ω∞ UEE Topology and Gap Engine — Phase 1

## Purpose

This increment adds a deterministic integrity validator and machine-readable report over the repository's existing authoritative inventories. It reconciles, but does not merge or replace:

- canonical event identity and mapping: `EVENTUALITY_CATALOG.json` and `UNIVERSAL_EVENTUALITY_REGISTRY.json`;
- the separate operational scenario namespace: `UEE_EVENTUALITY_MATRIX_V1.json`;
- the 36-week, 48-module competency specification.

## What it validates

1. Exactly E001–E160 in canonical catalog and universal registry, preserving order and identity.
2. Exactly 140 operational scenarios in A01–L10 / X01–X20, with unique IDs and complete one-to-one domain indexing.
3. No implicit semantic mapping between E-codes and operational scenario IDs.
4. Ten ordered TGA-Ω dimensions for every canonical event.
5. Six distinct lifecycle coverage dimensions for every canonical event.
6. A VERIFIED event mapping must have PASS in all six lifecycle dimensions.
7. Exactly 12 curriculum milestones and 48 unique modules M1.1–M12.4.
8. A 100-point curriculum scoring rubric and explicit module status vocabulary.

## Run

```bash
python scripts/validate_uee_topology.py
python scripts/validate_uee_topology.py --report /tmp/imia-uee-topology-report.json
python -m unittest tests.test_uee_topology -v
```

The validator uses Python's standard library. It does not mutate source inventories. The optional report is a derived artifact and does not write back to the canonical registry.

## Assurance semantics

The report distinguishes inventory integrity from runtime assurance. The 160 × 10 = 1,600 TGA cells and 160 × 6 = 960 lifecycle cells are assessment denominators, not coverage claims. Operational scenarios are a separate 140-row inventory, giving 300 bounded inventory rows in aggregate.

No mapping, handler, test, evidence receipt, independent reproduction, curriculum competency or TECT-X decision is inferred from a catalogue row. Unknown remains unknown. The report is BLOCKED for universal acceptance until all required evidence and governance gates are satisfied.

The tool deliberately reuses existing authority boundaries: canonical registry for event identity/coverage, ResearchEventStore for occurrence history, CampaignEvidenceRegistry for evidence/reproduction, and TECT-X for claim authorization. It creates no parallel registry or evidence store.
