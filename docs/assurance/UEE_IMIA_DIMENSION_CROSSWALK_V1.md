# UEE v1 ↔ IMIA coverage-dimension crosswalk

**Contract status:** proposed adapter contract, version 1.0.0.  
**Authority:** IMIA remains authoritative for its E001–E160 catalog, applicability, event store, evidence registry, recovery, and TECT-X governance.

## Why a crosswalk is required

The two six-dimension models are not the same six dimensions.

| UEE v1 | IMIA coverage dimension | Alignment |
|---|---|---|
| Detection | Detection | Direct |
| Classification | Classification | Direct |
| Handling | Handling | Direct |
| Persistence | Evidence persistence | Direct |
| Governance | Governance | Direct |
| Verification | No one-to-one coverage dimension | Verification gate only |
| No UEE v1 dimension | Recovery | IMIA host-specific |

Five concepts align directly. UEE Verification is an evidence/verification gate and must not be relabelled as IMIA Recovery or any other operational dimension. IMIA Recovery has no UEE v1 equivalent and must not be silently dropped or inferred from another status.

## Evidence and status rules

- A source PASS remains a host-reported coverage result; export does not promote it to UEE Verified.
- A UEE Verified status requires passing evidence bound to an exact commit. An adapter must not fabricate a digest, commit, artifact, or independent reproduction.
- IMIA Recovery remains independently reported in IMIA. UEE v1 consumers must preserve it as an explicit host extension or report that the field is not representable.
- Missing, unknown, blocked, stale, or inconclusive evidence never becomes PASS.
- This crosswalk is semantic metadata only; it does not authorize TECT-X transitions or replace ResearchEventStore or CampaignEvidenceRegistry.

## Canonical inventory and obligations

IMIA already maintains the identified E001–E160 catalog and its separate universal registry. The 160 × 6 IMIA coverage matrix therefore contains 960 event-dimension assessment slots. These are assessment obligations, not 960 verified controls. TGA's ten structural dimensions remain a separate analysis vector and must not be conflated with either coverage model.

## Implementation

The assurance/src/uee_compat.rs module contains exhaustive typed mappings in both directions. Tests enforce the five direct alignments, UEE's verification-gate-only behavior, and IMIA's host-specific recovery dimension.

## Acceptance boundary

This adapter contract does not establish that every event is implemented, every event is applicable, every control is effective, or the E001–E160 inventory is exhaustive of all future events. Runtime coverage and independent reproduction remain separate evidence obligations.
