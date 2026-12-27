# W27.68 — Gate B3b: SAT_bin TM2 machine construction plan

## Status and claim boundary

This artifact specifies the formal construction required to turn the existing
SAT_bin Boolean verifier into a Mathlib `Turing.TM2ComputableInPolyTime`
witness. It is a proof plan, not the witness itself. No polynomial-time TM2
claim is made by this document.

Baseline: main commit `47bf5dac61b39611cc7120197488c2f78b0a6590`.

## Existing proved interfaces

- `SAT_bin` is the language of bitstrings decoded by `decodeCNFFormula`
  whose decoded CNF is satisfiable.
- `satBinVerifier bits assignment` is total and rejects failed decodes.
- `satBinVerifier_correct` characterizes acceptance by a decoded formula,
  exact assignment length, and successful CNF evaluation.
- `mem_SAT_bin_iff_exists_satBinVerifier` proves existential-certificate
  correctness.
- `satBinVerifier_certificate_length_le_input_length` bounds every
  accepted assignment by the instance bit length.
- `BinaryNPVerifier.machine` requires one TM2 polynomial-time witness on
  `encodeBinaryPair`, whose length is exactly
  `2 * |instance| + 1 + |certificate|`.

These are semantic and size results. They do not construct the machine.

## Gate B3b objective

Construct one fixed finite-stack TM2 machine that, on every encoded pair
`1^|x| 0 x c`, outputs the one-bit encoding of
`satBinVerifier x c`. The machine must be total over all bitstrings in the
pair-input alphabet, including malformed instance and certificate payloads.

The intended theorem shape is:

```lean
theorem satBinVerifier_TM2 :
  Turing.TM2ComputableInPolyTime
    (fun pair : List Bool × List Bool =>
      encodeBinaryPair pair.1 pair.2)
    encodeDecisionBit
    (fun pair => satBinVerifier pair.1 pair.2)
```

The exact binder/type parameters must be aligned with the pinned Mathlib API
when implementing; this displayed shape records the repository interface,
not a compiled declaration.

## Machine decomposition

Use a finite control state with explicit phases. Do not hide parsing or list
operations inside an uncosted oracle transition.

1. **Pair boundary / input normalization**
   - Read the unary instance-length prefix and delimiter.
   - Separate exactly the next `|x|` bits as the instance.
   - Treat the remaining suffix as the certificate.
   - Prove the split is unique; malformed prefix or insufficient payload
     leads to a deterministic reject output.

2. **CNF header parser**
   - Parse unary variable count and clause count.
   - Preserve the remaining input cursor.
   - Reject missing delimiters and truncated headers.

3. **Clause/literal parser**
   - Iterate the declared clause count.
   - For each clause, parse its unary literal count.
   - For each literal, parse unary variable index and polarity bit.
   - Check `variableIndex < variableCount` before accepting the literal.
   - Reject truncated payloads and trailing instance bits.

4. **Assignment validation**
   - Check certificate length equals the declared variable count.
   - Do not use out-of-range default semantics to accept a malformed
     certificate.

5. **CNF evaluation**
   - Evaluate each literal from the certificate tape.
   - Disjoin within each clause and conjoin across clauses.
   - Preserve the established edge cases: empty formula accepts; empty clause
     rejects.

6. **Output / halt**
   - Emit exactly one output bit.
   - Halt on every input, including malformed encodings.

## Proof obligations (all required)

| ID | Obligation | Required evidence |
|---|---|---|
| B3b-1 | State and alphabet finiteness | Concrete `FinTM2` definition and finite control/state alphabets |
| B3b-2 | Pair framing | Machine-level correctness of unary length framing and extraction of `(x,c)` |
| B3b-3 | Parser simulation | Inductive invariant relating tape cursor/state to Lean decoder progress |
| B3b-4 | Malformed-input totality | Every parser failure state reaches reject and halt |
| B3b-5 | Assignment semantics | Machine check equals exact-length assignment predicate |
| B3b-6 | Evaluation semantics | Machine clause/formula accumulators equal `evalCNF` |
| B3b-7 | Output correctness | Halted output equals `encodeDecisionBit (satBinVerifier x c)` |
| B3b-8 | Uniform cost | One polynomial bounds every encoded pair, not per-input chosen bounds |
| B3b-9 | Mathlib bridge | Package the exact `TM2ComputableInPolyTime` field expected by `BinaryNPVerifier` |

## Cost model and bound strategy

Let `N = 2|x| + 1 + |c|`, the complete pair encoding length. All loops must
be bounded by data consumed from the input, never by an untrusted count without
a corresponding input-consumption argument.

A candidate implementation should use monotone tape scans and finite-state
accumulators. Avoid repeatedly rescanning a prefix or indexing a list from its
head inside nested loops; those operations can introduce quadratic or worse
cost under the TM2 step model.

The proof must account for:
- movement and symbol inspection;
- unary counter traversal and delimiter search;
- copying or preserving parsed fields, if the machine does so;
- variable-index lookup in the assignment;
- nested clause/literal iteration;
- malformed-input rejection paths;
- output writing and halting.

A conservative polynomial such as a sufficiently large explicit
`C * (N + 1)^k` is acceptable if each transition-cost lemma supports it.
Do not assert linear time merely from a RAM/vector analysis of the Rust code.

## Cross-language evidence

Rust `verify_sat_bin` remains an executable reference. Add differential fixtures
for valid, invalid, truncated, trailing-bit, out-of-range, empty-formula,
empty-clause, and wrong-assignment-length cases. These fixtures are regression
evidence only. They do not replace B3b-2 through B3b-9.

## Exit criteria

B3b is complete only when:
1. the concrete TM2 machine compiles under the pinned Lean/Mathlib toolchain;
2. its output is proved equal to `satBinVerifier` on every input pair;
3. a single polynomial step bound is proved for all encoded pairs;
4. an exact `TM2ComputableInPolyTime` witness is available for the
   `BinaryNPVerifier SAT_bin` constructor;
5. independent Lean replay and exact-head CI pass.

Only then proceed to instantiate `BinaryNPVerifier SAT_bin` and use the
existing runtime-composition theorem. No conclusion about P versus NP follows
from verifier membership in NP.
