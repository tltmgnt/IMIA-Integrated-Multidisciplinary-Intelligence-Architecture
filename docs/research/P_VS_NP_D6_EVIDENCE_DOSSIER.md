# P versus NP D6 — Independent Evidence and Counterexample Dossier

**Artifact:** IMIA-PVNP-D6-001  
**Status:** Evidence protocol and adversarial test specification  
**Claim state:** PROPOSED  
**Solution claim:** None

## 1. Purpose and acceptance boundary

D6 audits the evidence supporting the D1–D5 research artifacts. It does not decide P versus NP. Its job is to prevent scope inflation, expose missing proof bridges, preserve counterexamples and failed arguments, and define what an independent reviewer must reproduce.

A passing D6 test means the dossier is structurally complete and its governance invariants are enforced. It is not evidence that any open mathematical obligation has been discharged.

## 2. Claim and evidence ledger

| ID | Claim or obligation | Classification | Current evidence | Remaining requirement |
|---|---|---|---|---|
| C01 | P is a subset of NP under the standard deterministic/nondeterministic TM definitions | Established theorem | Standard complexity definitions and textbook theorem | Pin the exact machine model and encoding in any formal instantiation |
| C02 | 3SAT is NP-complete under polynomial-time many-one reductions | Established theorem | Cook–Levin theorem plus standard 3SAT reduction | Formalize the concrete encoding, reduction, and size/time bounds in the chosen Lean model |
| C03 | 3SAT in P implies P = NP | Established conditional theorem | NP-completeness and closure under polynomial reductions | Check concrete reduction interface and model compatibility |
| C04 | P = NP implies 3SAT in P | Established conditional theorem | 3SAT belongs to NP | State the standard model and language encoding |
| C05 | Fixed finite compositions of polynomial-time procedures remain polynomial when intermediate output sizes are polynomially bounded | Routine theorem candidate | D4-A1; abstract Lean cost-composition result in D5 | Review exact cost and output-length hypotheses |
| C06 | Every polynomial-time deterministic machine has polynomial-size circuit simulations | Routine theorem candidate | D4-B1 statement and standard simulation construction | Concrete formal construction, basis, encoding, and overhead |
| C07 | A candidate 3SAT solver is correct and polynomial-time on every input | Open positive-branch obligation | D4-A0/A2/A3 specifications | Exhibit one uniform decider and prove total correctness plus one global polynomial bound |
| C08 | 3SAT requires superpolynomial-size unrestricted circuits | Open negative-branch target | D4-B2 specification only | Prove the all-sufficiently-large-length lower bound for the fixed 3SAT function and circuit model |
| C09 | A restricted circuit lower bound transfers to unrestricted circuits | Conditional/open bridge | D4-B3 obligation only | Explicit simulation in the correct direction with quantified size overhead |
| C10 | D5 formal declarations establish a concrete 3SAT result | Not established / invalid inference | D5 explicitly uses an abstract ComplexityModel interface | Concrete model instantiation and statement-fidelity audit |
| C11 | Passing finite tests establishes unrestricted correctness or a global polynomial bound | Not established / invalid inference | Finite tests are diagnostics only | A mathematical proof covering all inputs and all lengths |
| C12 | A successful Lean build establishes that the formal statement matches the intended P-versus-NP problem | Not established / invalid inference | Kernel checks encoded declarations and dependencies | Independent statement-fidelity and axiom audit |

## 3. Adversarial counterexample and invalid-inference register

These entries are mandatory review challenges. They describe invalid inference patterns, not claimed counterexamples to P versus NP.

1. **Bounded SAT experiments ⇒ unrestricted polynomial algorithm.** Invalid. A finite set of instances cannot establish a single algorithm's correctness and polynomial runtime over all input lengths. Preserve the tested range and do not extrapolate.
2. **FPT in an unbounded parameter ⇒ polynomial time.** Invalid in general. A bound such as f(k)n^c is not a uniform n^d bound when k can grow with n and f is unrestricted. Require a global parameter-growth bound or a polynomial fallback.
3. **Restricted circuit lower bound ⇒ unrestricted lower bound.** Invalid without a transfer theorem. A lower bound for a subclass says nothing automatic about all circuits.
4. **P/poly circuits ⇒ uniform P.** Invalid. Polynomial-size circuit families may be nonuniform; a uniformity construction is a separate obligation.
5. **Infinitely many hard input lengths ⇒ eventually every length is hard.** Invalid. Infinitely often and for all sufficiently large n are different quantifiers.
6. **Correctness without a runtime bound ⇒ P membership.** Invalid. Total correctness does not imply polynomial time.
7. **Polynomial runtime without correctness ⇒ P membership for 3SAT.** Invalid. A fast procedure must decide the target language on every valid and malformed input under the fixed encoding.
8. **Abstract NP-complete equivalence ⇒ concrete 3SAT theorem.** Invalid without supplying the concrete complexity model, language, reductions, and their resource bounds.
9. **Lean kernel check ⇒ intended mathematical statement.** Invalid as a statement-fidelity inference. Kernel checking checks the encoded theorem relative to imports and axioms; it does not decide whether the encoding captures the intended informal claim.
10. **A proof barrier ⇒ theorem is impossible.** Invalid. Relativization, natural-proofs, and algebrization results constrain broad families of proof techniques under stated conditions; they are not impossibility theorems for resolving P versus NP.

For every challenge, reviewers should record: target artifact and claim ID, attempted construction or counterexample, exact assumptions, outcome (CONFIRMED_INVALID_INFERENCE / COUNTEREXAMPLE_FOUND / NOT_REPRODUCED / UNRESOLVED), reviewer, source commit, and reproducible artifact. A failed attack is not proof of the claim.

## 4. Statement-fidelity checklist

Before accepting a proof or lower bound, independently check:

- **Language:** one fixed 3SAT encoding, including malformed-string behavior and the characteristic function on every binary string.
- **Quantifiers:** distinguish for every n, infinitely many n, and all n greater than a threshold; distinguish constants fixed before inputs from input-dependent values.
- **Uniformity:** identify whether the object is one algorithm, a uniformly generated family, or a nonuniform circuit family.
- **Machine model:** specify deterministic/nondeterministic TM conventions, input representation, time measure, and polynomial simulation overhead.
- **Circuit model:** specify basis, fan-in, size measure, input length, and whether the lower bound concerns all circuits or a restricted subclass.
- **Reductions:** specify direction, totality, correctness, output length, and polynomial time.
- **Runtime:** include intermediate output sizes, preprocessing, fallback branches, and all subroutine costs.
- **Formal assumptions:** record imports, axioms, theorem dependencies, and any admitted placeholders; do not infer axiom-freedom from absence of a textual `sorry` token alone.
- **Statement matching:** compare the Lean theorem statement to the intended paper-level claim, not merely its name or comments.

## 5. Literature and barrier audit

- **Relativization:** Baker, Gill, and Solovay (1975), “Relativizations of the P =? NP Question,” *SIAM Journal on Computing* 4(4), 431–442, DOI: 10.1137/0204037. Oracle worlds exhibit differing P/NP relationships, showing that relativizing techniques alone cannot settle the unrelativized question.
- **Natural proofs:** Razborov and Rudich (1997), “Natural Proofs.” The barrier applies to a broad class of combinatorial circuit lower-bound arguments under specified pseudorandomness/cryptographic hardness assumptions; it is not a proof that circuit lower bounds cannot exist.
- **Algebrization:** Aaronson and Wigderson (2009), “Algebrization: A New Barrier in Complexity Theory.” Many techniques that go beyond simple relativization still fall within a broader barrier framework; this does not rule out all possible approaches.
- **Restricted circuit progress:** Williams (2011), “Non-uniform ACC Circuit Lower Bounds,” establishes a significant lower bound against a restricted circuit class, not the unrestricted 3SAT lower bound required by D4-B2.
- **Proof complexity:** every claim must name the proof system, encoding, and size measure. A lower bound for one proof system does not automatically imply a lower bound for all proof systems or P versus NP.

These references motivate route diversity and explicit bridge obligations. They must not be represented as proving the target separation.

## 6. Lean axiom and declaration audit protocol

For each D5 declaration and every future theorem promoted as evidence:

1. Pin the source commit, Lean toolchain, Mathlib revision, and build command.
2. Record the fully qualified declaration name and exact source range.
3. Run Lean's `#print axioms <declaration>` in the pinned project environment and retain the raw output.
4. Inventory transitive theorem dependencies and imported modules; distinguish kernel primitives from additional axioms.
5. Inspect all placeholders and trust escapes in the dependency closure, not only the new source file.
6. Have a reviewer compare the proposition, definitions, coercions, encodings, and quantifiers with the intended mathematical statement.
7. Reproduce the build from a clean checkout and preserve logs and artifact hashes.

D6 does not assert an axiom audit has already been run for D5. The raw Lean output and declaration inventory are evidence still to be collected.

## 7. Evidence package schema

Each evidence record must contain:
- stable record ID and claim ID;
- evidence class (SOURCE, FORMAL, COMPUTATIONAL, COUNTEREXAMPLE, REVIEW, or REPRODUCTION);
- status and scope;
- exact repository commit and artifact path;
- toolchain and command, when applicable;
- input domain and quantifiers;
- assumptions and known limitations;
- artifact digest or immutable run identifier;
- reviewer and independent reproduction reference, when available.

Missing evidence must be represented as missing, not inferred from a green CI badge. Failed and inconclusive attempts are retained.

## 8. Acceptance criteria for D6

- Machine-readable ledger contains every claim class above and preserves both resolution branches.
- Every invalid inference pattern is represented as an explicit adversarial test.
- Tests reject scope inflation, missing quantifiers, and automatic claim promotion.
- D5's abstract formalization is never mislabeled as concrete 3SAT formalization.
- No claim is marked SUPPORTED or VERIFIED solely because repository tests pass.
- Documentation links D1–D5 and clearly identifies open obligations.
- A reviewer can reconstruct which source commit and evidence artifacts support each entry.

## 9. Current conclusion

D6 establishes a disciplined evidence and attack protocol. It does not discharge D4-A0/A2/A3, D4-B2/B3, or the concrete D4-B1 formalization. It does not establish P = NP or P != NP. The next work is D7 route execution with independent research records and concrete theorem attempts.
