# P versus NP — Gate A concrete model and encoding inventory

**Status:** Research inventory; no new complexity theorem is claimed.  
**Reviewed mainline:** 2027-01-01, after the P versus NP Clay curriculum integration.  
**R05 disposition:** PR #955 remains closed and on hold. This inventory does not modify or reopen it.

## Purpose

Gate A fixes one concrete model and one canonical representation before a Cook–Levin bridge is attempted. This document distinguishes definitions and semantic results already present in Lean from the still-missing concrete machine-time and class-equivalence bridges.

## 1. Common binary model

The repository uses `List Bool` as the input-word representation and `BinaryLanguage := Set (List Bool)`.

| Item | Existing definition | Established in source | Remaining obligation |
|---|---|---|---|
| P decider | `BinaryPolynomialTimeDecider L` | Total Boolean decision function, exact correctness for every word, and Mathlib `TM2ComputableInPolyTime` witness with identity input encoding and one-bit output. | Instantiate for a concrete SAT decider only if one is supplied; none is implied. |
| P class | `BinaryP L := Nonempty (BinaryPolynomialTimeDecider L)` | Existential polynomial-time decider interface. | Prove the matching verifier inclusion in this same model. |
| NP verifier | `BinaryNPVerifier L` | Exact existential-certificate correctness, a single certificate-size polynomial, and a polynomial-time TM2 witness on encoded input/certificate pairs. | Instantiate the generic interface for `SAT_bin` with a concrete TM2 verifier. |
| NP class | `BinaryNP L := Nonempty (BinaryNPVerifier L)` | Existential verifier interface. | Establish verifier/NDTM equivalence under the chosen encoding if the nondeterministic-machine characterization is used. |

The verifier pair encoding `encodeBinaryPair` is unary input-length prefix, false delimiter, input bits, then certificate bits. Its exact length is `2 * word.length + 1 + certificate.length`.

`BinaryCertificateRuntime` composes the verifier runtime polynomial with the certificate-size polynomial and proves a uniform original-instance-length runtime majorant for accepted certificates. This is an algebraic bridge conditional on an instantiated verifier and its TM2 witness; it does not construct that verifier.

## 2. Canonical SAT representation and semantic verifier

The existing Lean CNF representation is in `IMIA.Complexity.CNFCertificate`:

- `CNFLiteral`, `CNFClause`, and `CNFFormula` define finite CNF syntax.
- `CNFWellFormed` bounds literal indices by the declared variable count.
- `CNFSatisfiable` requires an exact-length Boolean assignment satisfying the formula.
- `cnfAssignmentVerifier` checks exact assignment length and evaluates the clauses.
- `cnfAssignmentVerifier_correct` and `cnfSatisfiable_iff_exists_verified_assignment` prove finite semantic correctness.

The canonical binary encoding is `encodeCNFFormula` in `CNFSerialization`; `decodeCNFFormula` in `CNFDecoder` rejects malformed/truncated encodings, out-of-range literal indices, and trailing bits. The formula round-trip theorem is `decodeCNFFormula_encodeCNFFormula` (with its well-formedness premise).

**Already implemented:** `SAT_bin` is defined in `IMIA.Complexity.SATBinaryVerifier` as the language of bitstrings decoding to satisfiable CNF formulas. Malformed bitstrings are outside the language. The same module defines `satBinVerifier`, proves `satBinVerifier_correct`, and proves `mem_SAT_bin_iff_exists_satBinVerifier`.

**Already implemented:** `decodeCNFFormula_success_variableCount_le_input_length` in `CNFDecoderSizeBounds` proves the declared variable count is at most the serialized input length after successful decoding. The SAT verifier module derives its bounded-certificate membership result from this size discipline.

**Still missing:** a concrete Mathlib TM2 polynomial-time implementation witness for `satBinVerifier`. Semantic correctness and certificate-size bounds do not by themselves establish polynomial-time verification in the selected machine model.

DIMACS remains an external text interchange format, not the canonical complexity-theoretic encoding. Do not mix DIMACS text length, unary bitstring length, or Rust in-memory sizes.

## 3. Runtime and executable implementation boundary

| Artifact | Current result | Boundary |
|---|---|---|
| `BinaryCertificateRuntime` | Composes a verifier's pair-input runtime polynomial with its certificate-size polynomial. | Requires an actual `BinaryNPVerifier` instance; does not supply one. |
| `SATBinaryVerifier` | Defines `SAT_bin`, `satBinVerifier`, semantic correctness, and bounded-certificate characterization. | Does not yet provide the SAT verifier's TM2 polynomial-time witness. |
| `SATBinTM2Skeleton`, `SATBinTM2UnaryScan`, `SATBinTM2UnaryScanExecution` | Provide staged machine-level work toward a concrete SAT verifier. | Audit exact end-to-end connection to `satBinVerifier`; do not treat a skeleton or partial scan as the completed verifier. |
| `rust/imia-cnf` | Executable parser, serializer, evaluator, assignment checking, and tests. | Tests and finite fixtures are not a universal Lean/Rust refinement theorem or a TM2 complexity proof. |

## 4. Abstract interfaces and model boundaries

| Module | Reusable result | Explicit boundary |
|---|---|---|
| `ManyOneReduction` | Abstract reduction composition and NP-complete-language-in-P equivalence. | `ComplexityModel` is supplied abstractly; no concrete binary Cook–Levin reduction is instantiated. |
| `PolynomialBounds` | Polynomial growth closure under addition, multiplication, composition, and monotone domination. | Growth bounds do not prove computability or identify a concrete machine runtime. |
| `ProgramCostModel` | Exact-step operational interface and compositional cost laws. | Not itself a concrete TM transition-system construction. |
| `FinTM2Execution` | Execution/halting predicates and wrappers around Mathlib TM2 output witnesses. | Does not by itself provide a universal machine, encoded-machine compiler, or SAT verifier. |

## 5. Corrected dependency and evidence ledger

| ID | Obligation | Current evidence | Status / remaining exit condition |
|---|---|---|---|
| A1 | Fix binary word and machine interfaces | `BinaryDecision`, `BinaryCertificate` | INTERFACE_DEFINED; prove class bridges in the same model. |
| A2 | Fix canonical SAT bit encoding | `CNFSerialization`, `CNFDecoder`, round-trip theorem | IMPLEMENTED; malformed encodings rejected. |
| A3 | Define total `SAT_bin` language | `SATBinaryVerifier.SAT_bin` | SEMANTICALLY_DEFINED; no complexity-class membership inferred. |
| B1 | SAT assignment verifier semantics | `satBinVerifier_correct`; `mem_SAT_bin_iff_exists_satBinVerifier` | SEMANTICALLY_PROVED. |
| B2 | Bound witness size by serialized input | `decodeCNFFormula_success_variableCount_le_input_length` and bounded-certificate theorem | SIZE_BOUND_PROVED; verify dependency closure in the accepted build. |
| B3 | Prove SAT verifier polynomial-time in TM2 model | Generic `BinaryNPVerifier` and runtime-composition interface; staged SAT TM2 files | OPEN: construct and connect the concrete TM2 witness to `satBinVerifier`. |
| B4 | Prove Rust/Lean semantic refinement | Rust tests and finite fixture bridge | OPEN: universal refinement theorem; current evidence remains executable/finite. |
| C1 | Concrete Cook–Levin reduction | CNF syntax and parser foundations | OPEN: arbitrary NP machine encoding, total polynomial construction, both correctness directions. |
| D1 | Concrete P/NP class bridge | Abstract `ComplexityModel` closure theorems and binary P/NP interfaces | OPEN: same-model concrete theorem, including P-to-NP/verifier-NDTM connection. |
| E1 | Unrestricted SAT lower bound | Equality/separation research registers | OPEN; no artifact discharges it. |

## 6. Immediate implementation sequence

1. Audit `SATBinTM2Skeleton`, `SATBinTM2UnaryScan`, and `SATBinTM2UnaryScanExecution` against the semantic verifier's exact input/output encoding.
2. Prove the missing machine-level refinement and polynomial runtime bound for the actual `satBinVerifier`; keep each intermediate result explicitly partial.
3. Formalize the P-to-NP verifier construction in the same binary TM2 model, including the witness-ignored verifier and its encoded-pair cost.
4. Establish verifier/NDTM equivalence only after the nondeterministic machine model and branch semantics are explicitly defined.
5. Instantiate the reduction closure laws in the same concrete binary model.
6. Begin the concrete Cook–Levin construction after the target model, verifier, and cost conventions are stable.

This sequence closes the SAT membership foundation before attempting NP-hardness or a lower bound. It does not assume that any open step is easy or already proved.

## 7. Assurance status

- Binary P and NP-verifier interfaces: IMPLEMENTED.
- Canonical CNF encoding/decoder and round-trip: IMPLEMENTED.
- `SAT_bin` and semantic assignment verifier: IMPLEMENTED.
- Decoder-derived certificate-size bound: IMPLEMENTED.
- Concrete TM2 polynomial-time SAT verifier: OPEN.
- Concrete P-to-NP and verifier/NDTM equivalence in the selected model: OPEN.
- Concrete Cook–Levin reduction: OPEN.
- SAT lower bound: OPEN.
- P versus NP: OPEN; no equality or separation is claimed.

**Assurance disposition:** WP-01 is PARTIAL. The semantic and size-bound foundations are present, but the concrete machine-time and model-equivalence obligations remain unsatisfied. Software tests, Lean compilation, and finite experiments do not resolve P versus NP.
