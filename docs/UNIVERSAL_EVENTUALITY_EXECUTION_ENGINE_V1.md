# Universal Eventuality Execution Engine v1

## Scope and source authority

UEEE v1 unifies two distinct, versioned inventories without conflating their identifiers:

- The UEE operational matrix: 140 scenarios, IDs A01-L10 and X01-X20, defined by `docs/UEE_EVENTUALITY_MATRIX_V1.json`.
- The canonical eventuality registry: 160 identified events, IDs E001-E160, defined by `research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json` and mapped by `UNIVERSAL_EVENTUALITY_REGISTRY.json`.

The combined planning scope is 300 identified scenarios. This is a bounded inventory, not an exhaustive enumeration of future events. The two ID namespaces remain separate. A local or unknown identifier must never be silently assigned a canonical E-code.

## Runtime boundary

The Rust `assurance::ueee` module provides:

1. Strict parsing of both identifier families and range validation.
2. Explicit event-specific handler registration; duplicate or malformed registrations are rejected.
3. Exact-commit execution requests with executor and environment identity, evidence references, precondition state, authorization state, and attempt number.
4. Fail-closed outcomes for unknown IDs, stale commits, missing handlers, missing evidence, unsatisfied preconditions, or absent authorization.
5. A handler execution interface that returns a typed disposition and a declared recovery action.
6. Recovery requests that preserve the original occurrence, require a distinct linked recovery occurrence, and require a new attempt for non-idempotent work.
7. Independent-review evidence checks for distinct reviewer identity, separate environment, exact source commit, retained artifacts, and a passing replay result.
8. A hard separation between execution evidence and claim promotion: every execution receipt is `NOT_AUTHORIZED` for promotion. TECT-X remains the only governance authority.

The engine is an execution kernel, not a replacement for the authoritative stores. The Python adapter `src/imia/ueee_receipts.py` appends execution and recovery receipts to ResearchEventStore, checks occurrence uniqueness and recovery linkage against the persisted original, and binds receipts to the exact source commit and caller-supplied inventory digest. Independent reproduction remains under CampaignEvidenceRegistry. No parallel event journal or evidence registry is created.

## Handler implementation and status semantics

A handler registration is not itself a verified mapping. The engine refuses to infer handler availability from a catalogue row. Domain handlers must be implemented against their owning components and registered only after the mapping has a real source component, transition guard, test references, recovery procedure, and exact tested commit.

The first increment supplies the typed handler/recovery interfaces, durable receipt adapter, and adversarially tested dispatch/persistence controls. A subsequent CNF vertical slice now adds 20 explicit E001-E020 event policies in `src/imia/cnf_event_handlers.py`, consuming classifier occurrences from `rust/imia-cnf/src/eventuality.rs` and persisting non-promoting receipts. This is an executable handler slice, not 20 verified six-dimensional mappings and not completion of the 300 domain-specific handlers. Existing canonical registry coverage remains authoritative; the current registry reports 0/160 verified mappings and 0/960 passing six-dimensional cells. The 140 matrix scenarios remain SPECIFIED until their own scenario-level tests and evidence are attached.

## Evidence and acceptance

Every execution attempt should retain, at minimum:

- scenario ID and occurrence ID;
- exact source commit and relevant source/catalog digests;
- handler reference and handler version;
- executor identity and isolated environment identity;
- precondition and authorization results;
- input, output, diagnostic, and artifact references/digests;
- disposition, failure classification, recovery decision, and linked attempt;
- command/configuration, toolchain, resource envelope, timestamps, and exit result.

Evidence must be immutable or content-addressed and linked to the exact tested source. A successful handler result is not independent reproduction. Independent review requires a distinct reviewer and environment, replayable artifacts, and an explicit comparison method. Passing independent review only makes the evidence eligible for TECT-X governance; it does not accept a claim. Human/authorized governance remains required.

## Recovery semantics

- Retry the same attempt only when the operation is explicitly idempotent and the idempotency contract is retained.
- For non-idempotent operations, create a new attempt with a distinct occurrence ID linked to the original.
- Preserve raw diagnostics and the original occurrence.
- Quarantine corrupted, contradictory, stale, or untrusted evidence.
- Escalate when authorization, evidence, handler, or recovery authority is absent.
- If persistence fails, block dependent promotion; never report a durable receipt that was not committed.

## Adversarial test obligations

The Rust module tests identifier boundaries for all 300 IDs, malformed/out-of-range IDs, duplicate registration/occurrence handling, absent handlers, stale revisions, missing evidence, denied authorization, failed preconditions, unknown-event quarantine, unsafe retry of non-idempotent work, unlinked recovery, reviewer/executor collusion, shared execution/review environment, and failed independent replay.

These are engine-contract tests. They do not substitute for event-specific domain tests, fault injection against each owning component, independent reproduction of each applicable scenario, or formal proofs.

## Six-dimensional acceptance

For each of the 300 inventory rows, track independently:

1. Detection
2. Classification
3. Handling
4. Evidence persistence
5. Recovery
6. Governance

Each cell begins NOT_IMPLEMENTED / NOT_TESTED / UNKNOWN as appropriate. A PASS requires a named executable test, exact tested commit, retained artifact, and reviewable evidence. A VERIFIED mapping requires all six applicable dimensions to pass. Do not average away a failed or unknown dimension. Keep TGA-Ω's ten structural, functional, temporal, dependency, constraint, causal, evidence, recovery, governance, and learning dimensions as a separate diagnostic layer.

## Roadmap

| Milestone | Deliverable | Status |
|---|---|---|
| UEEE-01 | Preserve and combine the 140 + 160 source inventories | Implemented in this PR branch; exact-head CI pending |
| UEEE-02 | Typed Rust execution/handler/recovery kernel | Implemented in this PR branch; exact-head CI pending |
| UEEE-03 | Fail-closed gates and independent-review eligibility checks | Implemented in this PR branch; exact-head CI pending |
| UEEE-04 | Persist execution/recovery receipts through ResearchEventStore | Implemented in this PR branch; exact-head tests pending |
| UEEE-05 | Implement event-specific handlers by domain, preserving source mappings | Pending; no blanket handler claims |
| UEEE-06 | Scenario-specific fault injection, recovery, and replay tests | Pending |
| UEEE-07 | Independent clean-room reproduction and evidence intake | Pending |
| UEEE-08 | TECT-X governed six-dimensional acceptance and TGA reassessment | Pending |

## Assurance boundary

A passing Rust unit test establishes only the tested engine contract. It does not establish all 300 scenarios are handled, the authenticity of external evidence, the soundness of an independent verifier, a Lean theorem, or any unrestricted mathematical claim. Until the per-scenario evidence gates and authorized governance decisions are satisfied, the combined execution program remains BLOCKED for universal acceptance.
