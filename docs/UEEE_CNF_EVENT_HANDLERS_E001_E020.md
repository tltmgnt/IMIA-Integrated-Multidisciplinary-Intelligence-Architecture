# UEEE CNF Event Handler Slice E001-E020

## Scope

This increment adds explicit handling policies for the 20 CNF input-integrity eventualities E001-E020. The detector remains the Rust implementation in rust/imia-cnf/src/eventuality.rs; the Python adapter consumes its lossless EventOccurrence representation. It does not re-parse or synthesize a detector result.

## Runtime contract

Each event has a separately named handler reference and an explicit policy for execution disposition, recovery action, and terminal-disposition intent. Dispatch requires byte-pinned catalog and registry snapshots validated by the existing runtime snapshot validator, including source component, title, response, transition, and terminal disposition; the event-specific evidence keys emitted by the Rust classifier; content-addressed input/classifier artifact references; a full source commit, executor/environment identity, attempt number, and inventory digest; and durable receipt persistence through ResearchEventStore.

Unknown IDs, catalog drift, missing evidence, mutable artifact references, stale/malformed commit identities, and duplicate occurrences fail closed. The original input is never rewritten. A canonical serialization or normalized representation remains a separate artifact.

## Event-specific policy summary

| Events | Event-specific condition | Handling |
|---|---|---|
| E001 | Valid CNF | Record valid parse/canonical identity; do not promote |
| E002-E005 | Empty formula/clause, zero variables/clauses | Revalidate declared CNF semantics |
| E006-E008 | Duplicate literals/clauses, tautology | Record findings; preserve original bytes |
| E009-E012 | Out-of-range literal, invalid token, malformed header, clause-count mismatch | Reject and retain diagnostics |
| E013-E015 | Variable-count, clause-histogram, literal-count mismatch | Revalidate/reject manifest according to event-specific policy |
| E016-E017 | Input digest mismatch or post-capture mutation | Reject identity binding or invalidate dependent evidence |
| E018-E019 | Equivalent encodings or noncanonical serialization | Preserve distinct provenance and record separate canonical artifact |
| E020 | Unsupported encoding | Reject; never silently reinterpret |

## Assurance boundary

This is an executable handler slice for E001-E020, not 20 verified six-dimensional mappings. The adapter persists non-promoting execution receipts. It does not mutate registry coverage, create CampaignEvidenceRegistry reproductions, or issue TECT-X decisions. Canonical registry mapping/coverage fields remain unchanged until detection, classification, handling, persistence, recovery, and governance evidence is independently accepted.

## Tests

The public snapshot-bound dispatch entrypoint hashes both canonical source files, validates catalog/registry consistency, and binds the receipt inventory digest to the exact registry bytes. The regression suite exercises all 20 explicit handler IDs, event-specific evidence requirements, catalog/source/transition drift, unknown IDs, mutable or malformed artifact references, source commit binding, duplicate occurrence rejection, hash-chain integrity, and the non-promotion invariant.
