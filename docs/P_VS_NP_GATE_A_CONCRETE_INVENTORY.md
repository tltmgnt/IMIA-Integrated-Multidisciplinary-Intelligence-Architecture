# P versus NP — Gate A concrete model and encoding inventory

**Status:** Research inventory; no new complexity theorem is claimed.  
**Base reviewed:** `main` at `0469582c8cd8b3320ccc7acd089c97bc7d93cf68`.  
**R05 disposition:** PR #955 remains closed and on hold. This work does not modify or reopen it.

## Purpose

Gate A requires one concrete model and one canonical representation to be fixed before constructing the SAT language or attempting a Cook–Levin bridge. This document records what is already implemented, what its exact interface guarantees, and which links remain absent. It is an inventory, not a proof that the interfaces have been instantiated by a single SAT verifier.

## 1. Candidate common model

The current concrete binary decision interface is in `IMIA.Complexity.BinaryDecision`.

| Item | Existing definition | What is established | Remaining obligation |
|---|---|---|---|
| Input language | `BinaryLanguage := Set (List Bool)` | Languages are sets of finite Boolean words. | Choose the target language as a specific definition over this type. |
| P decider | `BinaryPolynomialTimeDecider L` | A total Boolean decision function, exact correctness for every word, and a Mathlib `TM2ComputableInPolyTime` witness using identity input encoding and a one-bit output. | Instantiate it for a concrete SAT decider only if one is supplied; no SAT algorithm is implied. |
| P class | `BinaryP L := Nonempty (BinaryPolynomialTimeDecider L)` | Existential polynomial-time decider interface in the binary model. | Keep this exact model consistent with NP and reduction definitions. |
| NP verifier | `BinaryNPVerifier L` | A Boolean verifier, exact existential-certificate correctness, one uniform certificate-size polynomial, and a polynomial-time TM2 witness on an encoded input/certificate pair. | Construct and prove the concrete SAT verifier satisfies every field. |
| NP class | `BinaryNP L := Nonempty (BinaryNPVerifier L)` | Existential verifier interface. | Connect it to the selected SAT language and the same binary encoding. |

The verifier pair encoding is already fixed by `encodeBinaryPair`: unary word-length prefix, false delimiter, word bits, then certificate bits. Its exact length is
`2 * word.length + 1 + certificate.length`.

`BinaryCertificateRuntime` composes the verifier runtime polynomial with the certificate-size polynomial and proves a uniform runtime majorant in the original word length for accepted certificates. This algebraic result is reusable, but only after a concrete verifier and its machine witness have been supplied.

## 2. Canonical SAT representation candidate

The existing Lean CNF representation is in `IMIA.Complexity.CNFCertificate`:

- `CNFLiteral`: natural variable index and Boolean polarity.
- `CNFClause`: finite list of literals.
- `CNFFormula`: declared variable count and finite clause list.
- `CNFWellFormed`: every literal index is below the declared variable count.
- `CNFSatisfiable`: an exact-length Boolean assignment satisfying the formula.
- `cnfAssignmentVerifier`: checks exact assignment length and evaluates all clauses.
- `cnfAssignmentVerifier_correct` and `cnfSatisfiable_iff_exists_verified_assignment`: finite semantic correctness.

The canonical binary encoding candidate is `encodeCNFFormula` from `CNFSerialization`. It uses unary self-delimiting counts for the variable count, clause count, and each clause's literal count; each literal carries a unary variable index and one polarity bit. The exact Lean decoder is `decodeCNFFormula` in `CNFDecoder`. It rejects missing delimiters, truncated payloads, out-of-range variable indices, and trailing bits.

The formula-level theorem `decodeCNFFormula_encodeCNFFormula` proves decoding a well-formed formula's canonical encoding returns that formula. The well-formedness premise is required because the decoder rejects out-of-range indices.

**Decision for Gate A:** use `List Bool` and the Lean `encodeCNFFormula` / `decodeCNFFormula` contract as the candidate `SAT_bin` representation. DIMACS remains an external text interchange format, not the canonical complexity-theoretic encoding. Do not silently mix DIMACS text length, unary bitstring length, or Rust in-memory sizes.

## 3. Rust executable implementation and assurance boundary

The `rust/imia-cnf` crate implements:

- the corresponding unary, literal, clause, and formula encoders/decoders;
- exact syntax decoding and a separate `decode_formula_well_formed` API;
- CNF evaluation and exact-length assignment checking;
- DIMACS parsing and assignment parsing;
- tests for round trips, truncation, trailing bits, invalid variable indices, empty formulas/clauses, and assignment behavior.

The validated Rust decoder enforces the same out-of-range-index acceptance condition as Lean's `decodeCNFFormula`. The repository also has a finite Lean-generated fixture bridge.

The current evidence is not a universal Rust/Lean refinement theorem. Rust tests and finite fixture comparisons do not prove all Rust executions correct, do not instantiate a polynomial-time TM2 witness, and do not prove a complexity-class statement. The current unary encoding is intentionally simple; no optimality claim is made.

## 4. Abstract interfaces that must not be mistaken for concrete instantiations

| Module | Reusable result | Explicit boundary |
|---|---|---|
| `ManyOneReduction` | Abstract reduction composition and NP-complete-language-in-P equivalence. | `ComplexityModel` is supplied abstractly; no concrete binary encoding or Cook–Levin construction is instantiated. |
| `PolynomialBounds` | Polynomial growth closure under addition, multiplication, composition, and monotone domination. | Growth bounds do not prove computability or identify a concrete machine's runtime. |
| `ProgramCostModel` | Exact-step operational interface and compositional cost laws. | It is not itself a concrete Turing-machine transition system. |
| `FinTM2Execution` | Execution/halting predicates and wrappers around Mathlib TM2 output witnesses. | It does not provide a universal machine, an encoded-machine compiler, or a SAT verifier. |
| `BinaryDecision` / `BinaryCertificate` | Concrete binary P and NP-verifier interfaces. | An interface field is not evidence that the SAT-specific implementation exists. |

## 5. Dependency table and ordered next steps

| ID | Required bridge | Existing support | Missing work / exit evidence |
|---|---|---|---|
| A1 | Freeze binary input and machine model | `BinaryLanguage`, `BinaryPolynomialTimeDecider`, `BinaryNPVerifier` | Record this model as the single target model; do not mix encodings or cost conventions. |
| A2 | Freeze canonical SAT bit encoding | `encodeCNFFormula`, `decodeCNFFormula`, formula round-trip theorem | Add decoder-success size bounds and explicit malformed-input language semantics. |
| A3 | Define `SAT_bin` | Finite `CNFSatisfiable` predicate and total decoder | Define membership on all bitstrings; malformed encodings must be rejected. |
| B1 | Construct SAT assignment verifier | `cnfAssignmentVerifier` and its correctness theorem | Define `verifySAT` by decoding the instance and checking the assignment; prove exact equivalence with `SAT_bin). |
| B2 | Bound witness size in serialized input length | Unary variable-count header and exact assignment length | Prove successful decoding implies declared variable count is at most input bit length; derive a uniform certificate-size polynomial. |
| B3 | Prove verifier polynomial time in the selected TM2 model | Generic `BinaryNPVerifier` interface and runtime-composition theorem | Construct the actual TM2 verifier or a verified compiler to it; prove the runtime bound is measured against the encoded pair. |
| B4 | Connect executable Rust and formal semantics | Rust tests and finite Lean fixture bridge | Prove a universal refinement relation or clearly retain a finite-evidence-only status. |
| C1 | Concrete Cook–Levin reduction | Existing CNF syntax and parser foundations | Encode an arbitrary NP machine, input, and time bound; prove totality, polynomial construction cost, and both correctness directions. |
| D1 | Concrete P/NP class bridge | Abstract `ComplexityModel` theorems | Instantiate reductions, closure, and class definitions in the same binary TM2 model. |
| E1 | SAT lower bound | Research routes and prior argument registers | Prove `¬ BinaryP SAT_bin` in the fixed model; no current artifact discharges this obligation. |

## 6. Immediate implementation sequence

1. Add the decoder-success bound needed to show that a valid formula's declared variable count is no larger than its serialized input length.
2. Define `SAT_bin` as a total language over `List Bool`, with malformed bitstrings rejected.
3. Define the SAT certificate verifier using the canonical decoder and exact assignment checker; prove both directions of verifier correctness.
4. Derive the certificate-size polynomial from the input-length bound and use the existing `BinaryCertificateRuntime` composition theorem.
5. Only then attempt a concrete polynomial-time TM2 implementation of that verifier and a Lean/Rust semantic bridge.
6. Begin Cook–Levin only after the target verifier and cost model are frozen.

This ordering closes the SAT membership foundation before attempting NP-hardness or a lower bound. It does not assume that any open step is easy or already proved.

## 7. Status

- Gate A inventory: documented in this file; model and encoding candidates identified.
- `SAT_bin` definition: not yet implemented.
- SAT-specific verifier: not yet implemented.
- Concrete TM2 polynomial-time SAT verifier: not yet implemented.
- Concrete Cook–Levin reduction: not yet established.
- SAT lower bound: open.
- P versus NP: unresolved; no equality or separation is claimed.
