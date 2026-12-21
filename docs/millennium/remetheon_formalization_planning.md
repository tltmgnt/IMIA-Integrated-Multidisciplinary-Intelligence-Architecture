# REMETHEON-to-IMIA formalization planning

## Purpose

The intake adapter preserves a REMETHEON research packet as an unverified IMIA candidate. This planner is the next, separate stage: it converts accepted intake metadata into a human-reviewable formalization task specification.

## Flow

`REMETHEON report → intake bundle → formalization plan → expert specification → Lean/Mathlib implementation → kernel check → separately governed claim review`

Run the planner from Python:

```python
from imia.remetheon_formalization import build_formalization_plan
plan = build_formalization_plan(intake_bundle)
```

## What a task contains

- Original candidate statement and assumption text.
- Quantifier scope requiring expert normalization.
- Explicit unresolved global bridge.
- A staged checklist for definitions, non-circularity, prerequisites, sublemma selection, and formal checking.
- Explicit state flags showing no Lean source, kernel check, registry write, claim promotion, or Millennium solution.

## Acceptance boundary

The plan is `PLANNING_ONLY`. An expert must approve the mathematical specification before Lean source is written. Lean checks only the proposition actually encoded and its dependencies; checking a sublemma does not prove the full Clay target.

Run:

```bash
pytest tests/test_remetheon_formalization.py
```
