# TGA-Ω∞ M2.1 — Recursive Decomposition Coverage

**Status:** Implemented on branch; exact-head verification pending  
**Scope:** Parent-obligation accounting for explicitly supplied child-gap decompositions  
**Compatibility:** Additive; does not change `tga_omega.py`, TIC, GSI, state envelopes, or TECT-X.

## Problem addressed

The existing recursive TGA analyzer traverses caller-supplied `GapDefinition` children and correctly reports depth, node-budget, and cycle truncation. It does not establish whether those children collectively account for the parent's declared obligations. A decomposition could therefore be structurally traversed while leaving part of the parent gap uncovered or assigning the same obligation to multiple children.

## Implementation

`src/imia/tga_decomposition.py` adds two immutable contracts:

- `GapObligation`: a uniquely identified parent obligation with a description.
- `ChildGapCoverage`: a child gap, its parent lineage, and the explicit obligation IDs it claims to cover.

`assess_decomposition(parent_gap_id, obligations, children)` validates identifiers and lineage, rejects unknown references and duplicate IDs, and returns per-obligation coverage:

- `COVERED`: exactly one child declares the obligation.
- `UNCOVERED`: no child declares the obligation.
- `OVERLAPPED`: more than one child declares the obligation.
- `DECOMPOSITION_COVERAGE_COMPLETE`: every declared obligation is covered exactly once.
- `INCOMPLETE`: any parent obligation is missing or overlapping.
- `IRREDUCIBLE`: no obligations and no children were supplied.

Invalid contracts raise `ValueError` rather than being silently normalized.

## Safety and assurance boundary

- Coverage completeness is not child-gap resolution.
- Child mappings are caller declarations; they are not inferred or authenticated.
- No plan is authorized, no repair is executed, and no gap is closed.
- The result explicitly sets closure and execution to `NOT_AUTHORIZED`.
- Evidence authenticity, independent verification, and TECT-X acceptance remain unassessed/not requested.
- This module does not change existing TGA recursion or GSI scoring.

## Focused verification

```bash
python -m pytest tests/test_tga_decomposition.py -q
```

Tests cover exact coverage, uncovered obligations, overlap, irreducible gaps, duplicate IDs, unknown references, wrong parent lineage, and duplicate references within one child.

**Acceptance status:** Source and tests committed to the feature branch. Hosted CI, full-suite compatibility, and independent review remain pending until completed on the exact branch head.
