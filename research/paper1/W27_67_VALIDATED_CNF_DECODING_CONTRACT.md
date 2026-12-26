# W27.67 — Validated CNF decoding contract

## Objective

Make the Rust/Lean CNF decoder acceptance boundary explicit without changing
existing Rust parser behavior or weakening the Lean decoder.

## Finding

The Rust `decode_formula` function parses the serialized structure and rejects
trailing bits, but historically did not enforce the semantic range condition
on literal variable indices. Lean's `decodeCNFFormula` enforces that condition
while parsing each clause.

A concrete distinguishing input is:

```text
[false, true, false, true, false, false, true]
```

It encodes zero declared variables, one clause, and one positive literal at
variable index zero. The syntax-only Rust parser accepts the structure, while
the formula is not well-formed and Lean's validated decoder rejects it.

## Non-breaking implementation

- Preserve `decode_formula` as the syntax-only exact decoder.
- Preserve `decode_formula_prefix` as the syntax-only prefix decoder.
- Add `decode_formula_well_formed`, which calls the exact syntax decoder and
  then checks every literal index against the declared variable count.
- Report the first invalid index through
  `DecodeError::VariableIndexOutOfRange`.
- Document the distinction in the crate README.

No existing public decoder was silently tightened, and no Lean definition or
theorem was modified.

## Verification added

Rust unit and integration tests cover:

1. The exact out-of-range counterexample: syntax-only decoding succeeds while
   validated decoding rejects it.
2. A valid empty formula and a valid one-variable unit formula.
3. Truncated payload and trailing-bit rejection through the validated API.
4. Preservation of the original prefix/syntax-only API behavior.

These are executable Rust tests. They do not constitute a new Lean theorem or
a proof of universal Rust/Lean refinement. The Lean decoder remains the
machine-checked reference for its own acceptance semantics; broader
cross-language equivalence requires a separately stated and proved relation.

## Contract after W27.67

| API | Structural parsing | Trailing bits | Variable-index range |
|---|---|---|---|
| Rust `decode_formula_prefix` | Yes, prefix | Preserves suffix | Not checked |
| Rust `decode_formula` | Yes, exact | Rejected | Not checked |
| Rust `decode_formula_well_formed` | Yes, exact | Rejected | Enforced |
| Lean `decodeCNFFormula` | Yes, exact | Rejected | Enforced |

## Explicit non-claims

- No universal Rust/Lean decoder refinement theorem is established here.
- No new Lean proof is claimed.
- No changes are made to assignment evaluation semantics.
- Passing Rust tests does not establish mathematical correctness beyond the
  tested executable cases.
