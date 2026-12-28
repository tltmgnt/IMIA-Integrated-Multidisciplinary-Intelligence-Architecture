# IMIA Ω∞ Universal Eventuality Registry — Implementation and Operating Model

**Status:** Initial executable foundation; per-event handlers and runtime coverage remain unverified.
**Canonical inventory:** 160 identified events, E001–E160, in `EVENTUALITY_CATALOG.json`.
**Agent:** `.github/agents/IMIA_OMEGA_UNIVERSAL_EVENTUALITY_AGENT.md`

## Architecture

```text
Canonical EVENTUALITY_CATALOG.json (identity + domain response)
                  |
                  v
UNIVERSAL_EVENTUALITY_REGISTRY.json (TGA + implementation + assurance mapping)
                  |
        +---------+----------+
        |                    |
        v                    v
Rust registry contracts   Catalog/registry validator
        |                    |
        v                    v
Fail-closed handler gate  CI contract checks
        |
        v
Existing ResearchEventStore ---> existing CampaignEvidenceRegistry
        |                               |
        +---------------+---------------+
                        v
                 TECT-X governance
                        |
                        v
          append-only occurrence + decision
                        |
                        v
             TGA reassessment / learning
```

The registry is a mapping layer, not a second event store or evidence authority. Occurrence history remains in the existing `ResearchEventStore`; independent reproduction evidence remains in `CampaignEvidenceRegistry`; TECT-X owns governance decisions.

## Universal per-event record

Each registry entry preserves the canonical event definition and adds:
- source and affected component mapping;
- ten TGA dimension assessments and gap references;
- upstream/downstream dependencies;
- transition guard, Rust handler, Lean invariant and test references;
- recovery procedure and evidence artifact references;
- TECT-X policy/decision references;
- six independent coverage statuses and exact tested commit.

Null references and `NOT_ASSESSED` / `NOT_MAPPED` are intentional. They mean the repository has not yet established the mapping. They must not be replaced with guessed component names or placeholder PASS values.

## TGA-Ω dimensions

| Dimension | Required analysis |
|---|---|
| Structural | Missing/changed components, relations, interfaces, required state |
| Functional | Required behavior unavailable or incorrect |
| Temporal | Ordering, deadline, timeout, lateness, interruption |
| Dependency | Upstream failure and invalidated downstream work |
| Constraint | Resource, policy, safety, or execution boundary |
| Causal | Observed cause vs inferred vs unknown |
| Evidence | Sufficiency, integrity, provenance, reproducibility |
| Recovery | Safe restoration, retry idempotency, history preservation |
| Governance | Authority, transition guard, claim scope |
| Learning | New eventuality candidate, failure pattern, TGA reassessment |

A TGA assessment is not a causal proof. Every causal status must distinguish observed, inferred, and unknown.

## Runtime semantics

The Rust `assurance::registry` module provides:
- canonical ID validation for exactly E001–E160;
- typed mapping, TGA and coverage contracts;
- verified-mapping validation requiring source, guard, handler, tests, all six PASS dimensions, and an exact 40-character tested SHA;
- fail-closed dispatch decisions for unknown, unmapped, and unverified events;
- handler registration/execution boundary requiring occurrence identity and evidence references;
- separate six-dimension coverage reporting and conservative aggregate.

The module is an execution boundary and typed contract. The JSON registry remains the catalog-linked mapping artifact. Event-specific handler registration is deliberately not claimed until each handler is implemented and tested against the owning component.

## Coverage

For each dimension (i):

`C_i = passing applicable event tests / applicable events`

Conservative aggregate:

`C_Ω = C_D × C_C × C_H × C_R`

Evidence persistence and governance are reported separately. An event is not PASS merely because its catalog row exists, a generic dispatcher compiles, or a metadata validator succeeds. PASS requires a test reference and exact tested commit. NOT_APPLICABLE requires an explicit event-specific justification.

## CI gates introduced

- Python standard-library validator checks all 160 IDs, order, uniqueness, catalog-field equality, ten TGA dimensions, six coverage dimensions, authoritative store integration, and no unbound PASS or fabricated handler mapping.
- Rust workflow runs formatting, compilation, unit tests, and Clippy on relevant changes.

## Current implementation boundary

Implemented in this increment:
1. Agent operating specification and mandatory IMIA Ω∞ workflow.
2. Machine-readable 160-entry registry derived from the canonical catalog.
3. Registry JSON schema.
4. Rust typed registry contracts, ID validation, coverage accounting, fail-closed dispatch, and handler interface.
5. CI workflow for registry contract and Rust assurance tests.

Not yet established:
- event-specific Rust handlers for E001–E160;
- verified component and dependency mapping for each event;
- per-event TGA assessment and Lean invariant correspondence;
- integration adapters to the authoritative stores and TECT-X decisions for every domain;
- passing runtime, adversarial, independent reproduction and recovery tests for each applicable event.

The correct initial coverage is therefore **0/160 verified mappings** until CI and event-specific implementation evidence prove otherwise. Catalog/registry consistency is not runtime coverage.

## Required execution sequence

1. Map one domain at a time, preserving catalog IDs.
2. Identify real component and store APIs before wiring handlers.
3. Implement Rust handler + transition guard + durable evidence integration.
4. Add positive, negative, boundary, concurrency and failure-injection tests.
5. Add Lean invariant only where a formal property is well-defined; prove correspondence separately.
6. Run replay and independent reproduction where applicable.
7. Update exact commit-bound coverage fields only after tests pass.
8. Recompute affected TGA gaps and record learning.
9. Stop dependent promotion whenever a required event is unknown, unhandled, evidence-deficient, or ungoverned.

## Research governance

Finite SAT/UNSAT outcomes, benchmarks, CI passes, software tests and successful event handling do not prove P=NP or P≠NP. This architecture preserves the scope of each claim and never upgrades empirical evidence into an asymptotic theorem.
