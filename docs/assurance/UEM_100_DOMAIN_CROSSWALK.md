# IMIA Ω∞ — UEM crosswalk governance

## Purpose

This is the review-gated crosswalk between the 100-domain UEM taxonomy and two existing inventories: the 140-scenario UEE operational matrix and canonical E001–E160 event catalog.

It is a mapping control plane, not a new event catalog. It preserves the IDs and ownership of all source inventories.

## Fail-closed policy

- No semantic mappings are inferred from similar labels, shared family names, or numeric proximity.
- A proposed mapping is not an approved mapping.
- An APPROVED mapping requires a non-empty rationale, evidence references, reviewer identity and ISO-8601 review timestamp.
- Every target ID must exist in the exact source inventory declared by target_kind.
- A mapping does not imply that a scenario/event is implemented, tested, independently reproduced, or accepted.
- Mapped-domain count is derived only from domains with at least one approved mapping.
- Many-to-many mappings are allowed, but mapping IDs are globally unique and duplicate targets within one taxonomy domain are rejected.

## Relationship types

- `direct`: the source item is judged to represent the taxonomy domain directly.
- `supporting`: the source item provides evidence or coverage relevant to the domain but is not equivalent to it.
- `overlap`: the source item intersects the domain but does not fully represent it.

These labels describe a reviewed relationship, not a coverage claim.

## Current baseline

All 100 domains are UNMAPPED. The mapping arrays are intentionally empty. No automatic crosswalk is claimed.

## Validation

```bash
python tools/validate_uem_crosswalk.py
python -m unittest discover -s tests -p 'test_uem_crosswalk.py' -v
```

The validator loads the taxonomy, UEE matrix and canonical catalog from repository paths and checks exact target existence. It does not modify source inventories, create mappings, validate runtime behavior or make TECT-X decisions.
