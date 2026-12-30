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

- Python validator uses the repository's pinned `jsonschema` development dependency to validate both Draft 2020-12 schemas and both catalog/registry instances. It additionally checks canonical ID ordering, catalog-field equality, catalog schema identity, ten TGA dimensions, six coverage dimensions, dependency references, mapping-state invariants, and exact-commit evidence for PASS.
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

The current register reports **0/160 verified mappings**, **0/160 events with any PASS coverage dimension**, and **0/160 TGA-assessed events**. Across six dimensions, **0/960 coverage cells are PASS**; all 960 remain `NOT_IMPLEMENTED`. These are recorded register dispositions, not proof that no relevant code exists elsewhere. Catalog/registry consistency is not runtime coverage.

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


## Register authority and reconciliation rules

The repository contains several event-related registers with deliberately different scopes:

| Artifact | Authority and scope |
|---|---|
| `EVENTUALITY_CATALOG.json` | Canonical identified inventory E001–E160 and domain-level response contract |
| `UNIVERSAL_EVENTUALITY_REGISTRY.json` | Canonical catalog-linked implementation, TGA, dependency, test and coverage mapping |
| `MODULE_13_EVENT_CATALOG.json` | Module 13 adapter-local event types (M13-TECT-xxx); these are not canonical E-codes |
| `EVENT_SCHEMA.json` | Shape of an individual durable occurrence record; not the inventory schema |
| `EVENTUALITY_TRACEABILITY.csv` | Research work-item obligations and evidence status; not an alternate event catalog |
| `EVENTUALITY_MASTER_MATRIX.md` | Human-readable domain inventory and response rationale; must remain aligned with canonical IDs |

No local module ID is promoted to a canonical event ID by name similarity. A mapping requires an explicit reviewed relation and evidence. ResearchEventStore remains the occurrence authority, CampaignEvidenceRegistry remains the independent-reproduction authority, and TECT-X remains the governance authority.

## Validator hardening

The registry gate now:
1. Checks both JSON Schema documents against Draft 2020-12 meta-schema.
2. Validates the canonical catalog and universal registry instances against their respective schemas.
3. Checks registry catalog schema identity and relative catalog reference.
4. Checks canonical catalog and registry IDs are unique, ordered and complete.
5. Rejects unknown, duplicate and self-referential dependency IDs.
6. Prevents UNMAPPED and PARTIALLY_MAPPED rows from claiming PASS.
7. Requires mapped handlers to identify source, transition guard, handler and test references.
8. Requires every PASS cell to have test references and an exact 40-character commit SHA.
9. Requires VERIFIED mappings to satisfy all six coverage dimensions.

Schema/metadata validation still does not execute handlers, prove evidence authenticity, or establish mathematical correctness.


## Universal Eventuality Execution Engine v1 (implementation increment)

The typed Rust execution kernel is documented in `docs/UNIVERSAL_EVENTUALITY_EXECUTION_ENGINE_V1.md` and implemented in `assurance/src/ueee.rs`. It recognizes both source identifier families (140 operational matrix IDs and 160 canonical E-codes), requires explicit handler registration, binds execution requests to an exact source commit, blocks missing preconditions/authorization/evidence, preserves original occurrences during recovery, and validates independent-review separation. Execution receipts are explicitly `NOT_AUTHORIZED` for promotion; ResearchEventStore, CampaignEvidenceRegistry, and TECT-X retain their existing authority boundaries.

This increment does not provide 300 domain-specific handlers or claim per-event verification. The 140-row matrix is imported as a versioned source artifact; the 160-row canonical inventory and mapping registry remain unchanged. Event-specific domain handlers for the full inventories, per-scenario fault injection, independent reproduction, and TECT-X acceptance remain pending. The Python UEEE receipt adapter now appends execution and linked recovery receipts through ResearchEventStore, with exact-commit/inventory-digest binding and non-promotion semantics. See the UEEE v1 roadmap for exact milestone states.
