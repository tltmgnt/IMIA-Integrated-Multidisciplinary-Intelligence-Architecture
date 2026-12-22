# Millennium Statement-Scope Comparison

## Purpose

The comparator creates a deterministic first-pass comparison among the official Clay problem statement, the principal proposition in a manuscript, and the proposition encoded by a Lean declaration. It is designed to expose omitted hypotheses and obvious textual scope drift before human mathematical review.

## Compared fields

Each source is transcribed into the same required vocabulary: `domain`, `hypotheses`, `quantifiers`, `conclusion`, `initial_conditions`, `boundary_conditions`, `forcing_conditions`, and `regularity_assumptions`.

The comparator reports pairwise comparisons, matching fields, mismatches, missing fields, and exact mismatch text. It folds whitespace only. It does not normalize mathematical notation or infer logical equivalence.

## Statuses and precedence

- `MISMATCH`: at least one populated field differs. A known contradiction takes precedence over missing fields.
- `INCOMPLETE`: no populated field differs, but one or more required fields are absent or blank.
- `STRUCTURALLY_ALIGNED`: every required field is present and transcribed strings match after whitespace folding.

The same precedence is applied to pairwise and aggregate results: mismatch, then incomplete, then structural alignment. Missing fields remain listed even when a mismatch determines the status.

## Explicit non-claims

Every report sets `semantic_equivalence`, `proof_validity`, and `millennium_problem_resolution` to `NOT_ASSESSED`. The tool does not authenticate sources, validate transcriptions, parse formal mathematics, run Lean, audit proof dependencies, or perform independent review. Textual alignment is not proof that the manuscript and Lean declaration are mathematically equivalent or that either solves the official problem.

## Example

```python
from imia.millennium_scope_comparator import compare_millennium_statement_scopes

report = compare_millennium_statement_scopes(
    official=official_scope,
    manuscript=manuscript_scope,
    lean=lean_scope,
)
```

For Navier-Stokes, record the domain, force, initial data, boundary conditions, regularity, and quantifiers. For BSD, distinguish rank equality from the full leading-term formula. A field that cannot be transcribed confidently must remain blank and produce an incomplete comparison rather than being guessed.

## Review gate

A human reviewer must inspect the source documents and formal declarations, confirm every transcription, interpret differences, and document whether the encoded theorem implies the official statement. This report is triage evidence only and cannot promote a claim.
