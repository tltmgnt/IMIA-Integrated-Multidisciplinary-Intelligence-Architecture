# IMIA Ω∞ — UEM 100-domain taxonomy overlay

## Purpose

This file defines a stable 100-domain vocabulary for eventuality discovery across IMIA engineering and research components. It is a **non-authoritative overlay**, not a replacement event registry and not evidence that any domain is implemented or covered.

## Existing authoritative inventories

This overlay explicitly preserves the existing sources of truth:

- Operational scenarios: `docs/UEE_EVENTUALITY_MATRIX_V1.json` (140 scenarios: A01–L10 and X01–X20).
- Canonical identified events: `research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json` (E001–E160).
- Canonical six-dimensional mapping and coverage: `research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json`.

The 100 domain IDs (`UEM-D001`–`UEM-D100`) are taxonomy labels only. They are not event IDs. No scenario or canonical event mapping is inferred by name similarity, family membership, or proximity. Explicit crosswalks require separate review and approval.

## Ten families

| Family | Domain IDs | Focus |
|---|---|---|
| Structural | UEM-D001–UEM-D010 | Component existence, shape, identity and architecture |
| Functional | UEM-D011–UEM-D020 | Outputs, inputs, boundaries and behavioral degradation |
| Temporal | UEM-D021–UEM-D030 | Ordering, deadlines, concurrency and liveness |
| Data | UEM-D031–UEM-D040 | Completeness, integrity, provenance and availability |
| Agentic | UEM-D041–UEM-D050 | Reasoning, tool use, coordination and autonomy boundaries |
| Security | UEM-D051–UEM-D060 | Authentication, privilege, cryptography and trust |
| Distributed | UEM-D061–UEM-D070 | Workers, messages, partitions and distributed state |
| Recovery | UEM-D071–UEM-D080 | Retries, interruption, rollback and disaster recovery |
| Epistemic | UEM-D081–UEM-D090 | Claims, evidence, uncertainty, proof and reproducibility |
| Governance | UEM-D091–UEM-D100 | Authorization, policy, audit, drift and newly discovered events |

## Mapping and status policy

Every domain begins with:

- `scenario_mapping_status = UNMAPPED`
- `operational_scenario_refs = []`
- `canonical_event_refs = []`
- `coverage_status = NOT_ASSESSED`

A future crosswalk must identify the exact source inventory and IDs, explain semantic equivalence, state the mapping authority and review record, and preserve one-to-many or many-to-one relationships explicitly. Mapping does not imply implementation or verification.

Do not mark a domain PASS because a related scenario passed. Scenario-level evidence remains attached to its owning scenario and exact tested commit. Aggregate reports must preserve unknown, blocked, not applicable and failed states rather than averaging them away.

## Validation

Run:

```bash
python tools/validate_uem_100_domain_taxonomy.py
python -m unittest discover -s tests -p 'test_uem_100_domain_taxonomy.py' -v
```

The validator checks the fixed 100 IDs, ten families of ten, unique identities, and fail-closed mapping/coverage defaults. It does not execute eventualities, verify source inventory contents, authenticate evidence, or authorize TECT-X transitions.

## Acceptance boundary

This increment establishes taxonomy integrity only. It does **not** claim:

- 100 domains are exhaustive;
- all 1,500 domain/state combinations are applicable;
- the 140 UEE scenarios or 160 canonical events are covered by the overlay;
- any runtime handler or mitigation is verified;
- any TECT-X acceptance or mathematical proof has occurred.

Next increments should build a reviewed crosswalk, applicability rules, dependency-aware scenario selection, and evidence-backed coverage integration with the existing UEE and TGA engines.
