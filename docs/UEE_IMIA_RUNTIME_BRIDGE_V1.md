# UEE–IMIA Runtime Bridge v1

## Runtime contract

The adapter validates caller-pinned canonical catalog and registry bytes, confirms the complete ordered E001–E160 inventory and duplicated definition fields, resolves one canonical event, validates an existing CampaignEvidenceRegistry campaign, observes an explicit TECT-X decision, and appends an audit event to ResearchEventStore.

## Fail-closed behavior

No event is appended if snapshot digests differ, JSON/schema/authority identity is invalid, event inventories are incomplete or reordered, catalog and registry definitions drift, campaign evidence or reproduction validation fails, no accepting TECT-X decision exists, or the TECT-X decision omits campaign evidence references.

## Authority boundaries

- ResearchEventStore is the durable append-only hash-chained journal.
- CampaignEvidenceRegistry is currently in-memory; the adapter validates it but does not make it durable.
- TECT-X Controller is currently in-memory; the adapter observes its explicit decision but does not authenticate the actor or persist the controller state.
- The adapter does not perform claim transitions, promote six-dimensional coverage, infer handler implementation, authenticate snapshot origin, or establish scientific truth.
- SHA-256 binds supplied bytes only. The caller must obtain/pin those bytes through a trusted checkout or release process.

## Verification

Tests cover valid append, tampered snapshot rejection, definition drift, non-accepting TECT-X rejection, campaign validation failure, and missing TECT-X evidence references.
