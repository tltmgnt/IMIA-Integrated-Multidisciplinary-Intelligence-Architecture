# W27.67 — SAT_bin finite-TM2 machine design (B3b)

## Status and scope

This document fixes the implementation contract for the next formal gate. It is a design artifact, not a TM2 implementation, simulation theorem, or polynomial-time witness. The concrete target remains the existing `satBinVerifier` in `IMIA.Complexity.SATBinaryVerifier`, on the existing `encodeBinaryPair` input convention.

B3a is the Rust verifier. B2 is the Lean language/verifier correctness theorem. Neither establishes that the verifier is computable by a concrete `Turing.FinTM2` machine in polynomial time.

## Source contracts inspected

- `CNFUnaryDecoder.lean`: unary natural = a run of `true` bits terminated by `false`; missing delimiter rejects.
- `CNFDecoder.lean`: formula = unary variable count, unary clause count, then exactly that many clauses; each clause begins with a unary literal count; each literal is a unary variable index followed by one polarity bit. Indices must be below the declared variable count. No trailing bits are accepted.
- `SATBinaryVerifier.lean`: malformed formula encodings reject; valid encodings require an assignment of exactly `variableCount` bits; formula evaluation is conjunction of clauses, each clause disjunction of literals.
- `BinaryCertificate.lean`: machine input is `encodeBinaryPair(instance, assignment)` = unary instance-length prefix, false delimiter, instance bits, then assignment bits.
- Mathlib `FinTM2`: finite stack-index type, finite stack alphabets, finite label type, finite internal-state type. Stack values are unbounded lists. Statements provide `push`, `peek`, `pop`, `load`, `branch`, `goto`, and `halt`.

## Machine representation

Use a finite stack-index type with the following logical roles:

1. `input`: unread encoded pair.
2. `instance`: the extracted CNF bitstring, in a documented stack order.
3. `assignment`: certificate bits, in a documented stack order.
4. `assignmentScan`: temporary scan/copy of the assignment.
5. `counter`: unary counter for the instance-length prefix and later variable-count checks.
6. `clauseCounter`: unary remaining-clause count.
7. `literalCounter`: unary remaining-literal count for the current clause.
8. `indexCounter`: unary literal variable index.
9. `scratch`: reversal and restoration workspace.
10. `output`: exactly one Boolean decision bit at halt.

All stack alphabets can be `Bool`; therefore each is finite. The internal control is a finite inductive enumeration of parser/evaluator phases. No natural number, list, formula, variable index, clause count, or unbounded cursor may be stored in internal state. Such data must be represented by stack contents.

The implementation must define and prove `Fintype`/decidable equality instances for stack indices, labels, and control state, and show the `FinTM2` finiteness obligations are discharged constructively.

## Input framing protocol

Given initial input stack contents `encodeBinaryPair(bits, assignment)`:

1. Consume the initial unary word-length prefix. For each `true`, push one marker onto `counter`; the first `false` terminates the prefix. Missing delimiter rejects.
2. Consume exactly the number of bits represented by `counter` into `instance`. If input ends early, reject.
3. The remaining input bits are the certificate; transfer them to `assignment`.
4. Preserve a fixed orientation invariant for every stack. Since TM2 `push` adds at the head and `pop` removes the head, each reversal/restore phase must state whether its stack represents forward or reverse order.
5. Reject any mismatch between the framed instance length and the actual number of consumed bits. The frame delimiter is not part of the instance.

The framing protocol is separate from the CNF parser. It must not silently reinterpret an ill-framed pair.

## CNF parser protocol

Parse the `instance` stack according to the canonical grammar:

- Unary variable count; missing delimiter rejects.
- Unary clause count; missing delimiter rejects.
- For each declared clause: unary literal count; missing delimiter rejects.
- For each declared literal: unary variable index, then exactly one polarity bit; either missing part rejects.
- Check each variable index is strictly less than the declared variable count.
- After the declared clauses, require the instance stack to be empty. Any remaining bit rejects.

Counters are unary stacks. A decrement is one pop; a zero test is a peek/pop-empty branch. A counter may be reused only after a lemma proves it is empty or after a cleanup routine empties it.

## Certificate validation and evaluation

- First check assignment length equals the parsed variable count. Use a copy/scan protocol with a unary counter; reject if the assignment ends early or contains an extra bit after the counter reaches zero.
- For each literal, locate the corresponding assignment bit by scanning a preserved assignment copy using the unary index counter. No random-access operation is assumed.
- A literal is true iff its variable bit equals its polarity convention. The implementation must align the polarity convention exactly with `evalLiteral` in `CNFCertificate.lean`; do not infer it from the name `positive`.
- Track one finite Boolean flag for whether the current clause has seen a true literal and one for whether all completed clauses remain true.
- Empty clause evaluates false; empty formula evaluates true. These boundary cases must be explicit in the control-flow proof.
- On every rejection path, output false. On successful completion, output true. Halt with exactly one output bit and no other output-stack content.

## Required proof sequence

### B3b.1 — finite machine skeleton
Define stack indices, Boolean alphabets, finite control, labels, and a `FinTM2` value. Prove the finiteness instances and the shape of initial/final configurations. This stage alone does not claim the machine computes the verifier.

### B3b.2 — framing submachine
Implement the pair decoder and prove it produces exactly the instance and assignment stacks iff the input is a valid `encodeBinaryPair` framing. Prove rejection on missing prefix delimiter and short instance payload.

### B3b.3 — CNF parser submachine
Implement unary fields and literal parsing. Prove parser soundness/completeness against `decodeCNFFormula`, including out-of-range indices, truncated fields, and trailing bits.

### B3b.4 — assignment/evaluation submachine
Prove exact assignment-length checking and equivalence of stack evaluation with `cnfAssignmentVerifier`. Include empty formula, empty clause, repeated literals, both polarities, and boundary variable indices.

### B3b.5 — whole-machine correctness
Compose submachines and prove for every pair `(bits, assignment)` that the output is exactly `satBinVerifier bits assignment`. The machine must halt on every input, including malformed encodings.

### B3c — polynomial-time witness
Only after B3b.5, establish an explicit uniform step bound in the complete encoded-pair length. Count each TM2 statement step, stack traversal, copy, reversal, counter operation, and cleanup. A conservative quadratic bound is a candidate only if the implementation's nested scans are proved to fit it; otherwise derive a larger polynomial. Then package the concrete witness as `TM2ComputableInPolyTime` with the exact encoders already used by `BinaryNPVerifier`.

## Complexity accounting obligations

Let `N` be the complete encoded-pair length. Every parsed unary count, literal index, clause, literal, and assignment bit is at most `N). A design with at most `O(N)` literal evaluations and at most `O(N)` assignment traversal per literal suggests an `O(N^2)` upper bound, but this is not yet a theorem. Reversal, copying, restoration, and counter cleanup may add further scans. The proof must derive a concrete polynomial from the actual program tree and loop invariants; no informal big-O statement can fill the `outputsFun` field.

## Adversarial and boundary fixture matrix

The implementation and equivalence proof must cover:

- missing/unterminated pair-length prefix;
- pair length larger than remaining input;
- empty instance and empty assignment;
- missing variable-count or clause-count delimiter;
- truncated literal-count or variable-index unary field;
- missing polarity bit;
- variable index equal to variable count and greater than it;
- assignment shorter or longer than variable count;
- trailing instance bits;
- zero clauses (true empty conjunction);
- one empty clause (false empty disjunction);
- all-positive, all-negative, repeated, and mixed-polarity literals;
- variable indices zero and variable-count minus one.

Fixtures support the proof and differential test bridge; a finite fixture set is not a substitute for the universal theorems.

## Explicit non-claims

This design does not establish a TM2 machine, a polynomial-time witness, Cook–Levin, a lower bound, or either side of P versus NP. It records the construction and proof obligations needed to make those claims responsibly.
