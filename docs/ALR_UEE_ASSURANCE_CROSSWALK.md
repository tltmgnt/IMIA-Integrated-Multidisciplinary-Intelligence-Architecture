# ALR Evidence Verifier — UEE Six-Dimension Assurance Crosswalk

This crosswalk adopts the six independent assurance dimensions defined by Universal Eventuality Engineering (UEE). The local ALR event identifiers are scoped component identifiers, not canonical UEE taxonomy identifiers. IMIA does not define E001–E160 or imply that the taxonomy has been approved.

| UEE dimension | ALR interpretation | Current boundary |
|---|---|---|
| Detection | Detect malformed, altered, missing, or inconsistent evidence | Rust schema/field checks and digest/replay/ledger checks; exact-head tests pending |
| Classification | Distinguish supported synthetic records from unsupported modes and states | Schema version, simulation/synthetic markers, status and gate checks |
| Handling | Fail closed when an obligation is unmet | CLI rejection and nonzero exit; formatting and integration verification pending |
| Persistence | Preserve assessed artifact and source references | Bundle and ledger digests exist; durable event storage and append-only recovery remain host responsibilities |
| Governance | Prevent software verification from promoting scientific claims | No-claim-promotion invariant; TECT-X remains the claim authority |
| Verification | Establish reproducible evidence that controls work | Rust unit and Python-to-Rust integration tests are present; exact-head passing evidence is pending |

## UEE status semantics

The catalog includes six dimension assessments per local event. It uses UEE-compatible statuses: `not_assessed`, `unmapped`, `partially_mapped`, `mapped`, `verified`, `regression_detected`, `blocked`, and `inconclusive`.

- `mapped` is a requirement/control mapping, not a test result.
- `verified` requires passing evidence bound to an exact 40-character commit SHA and a 64-character SHA-256 artifact digest.
- Failed, inconclusive, stale, absent, or unbound evidence cannot satisfy verification.
- The current catalog intentionally contains no `verified` dimension assessments.
- Event-level `NOT_TESTED` / `NOT_IMPLEMENTED` statuses are operational dispositions and are distinct from UEE dimension coverage statuses.

## Registry and authority boundary

UEE owns reusable schemas, contracts, and reference assurance semantics. IMIA consumes those semantics through a component-specific adapter/catalog. IMIA does not duplicate or claim ownership of the canonical eventuality taxonomy, nor does it replace the CampaignEvidenceRegistry, TECT-X, or any application-specific event store.

## Acceptance boundary

A passing local test establishes only the tested software invariant. A mapped control is not a verified control. Agreement between Python and Rust does not prove mathematical correctness or scientific truth. Synthetic evidence is not physical measurement or independent scientific reproduction.


## Pinned UEE source contract

This mapping is pinned to Universal-Eventuality-Engineering commit `28d424b27227635913f6e250a7253e964f73462d`. Revalidate the schema and dimension/status mapping when the UEE contract changes; do not silently follow a moving default branch.


## Durable event persistence bridge

ALR occurrences now have a Rust adapter to the repository's existing assurance::eventuality::EventJournal. It deliberately records ALR-local IDs as UNCLASSIFIED until a canonical taxonomy mapping is explicitly reviewed. The local identifier is retained in the occurrence type and evidence references; unclassified records cannot transition to verified, reproduced, governed, or accepted states.

This is a reuse adapter, not a new registry. The journal is append-only at the API boundary and fails closed on malformed/truncated history, but it is not a cryptographic hash chain. ResearchEventStore, CampaignEvidenceRegistry, and TECT-X retain their distinct authorities. The adapter is not yet called by the ALR CLI, and crash recovery, restart, and supersession fault-injection evidence remains pending.
