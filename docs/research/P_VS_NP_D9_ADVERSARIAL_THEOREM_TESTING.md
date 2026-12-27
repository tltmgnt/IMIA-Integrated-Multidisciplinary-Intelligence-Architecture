# P vs NP D9 — Adversarial Theorem Testing

**Status:** adversarial review protocol and attack register; no P-vs-NP theorem is claimed.

## Objective

D9 attempts to falsify the D1–D8 theorem statements and implication chains before any result is promoted. It tests both branches:
- **Positive branch:** construct one deterministic polynomial-time 3SAT decider, correct on every encoded input.
- **Negative branch:** prove a sufficiently strong unrestricted lower bound, or establish another valid route to P != NP.

An adversarial test can expose a defect or strengthen a proof obligation. Passing this register does not prove a theorem.

## Attack register

| ID | Attack | Failure being sought | Required disposition |
|---|---|---|---|
| A1 | Quantifier weakening | Replace every exponent / all sufficiently large lengths by one exponent or infinitely many lengths | Reject as insufficient for D8-T2 |
| A2 | Uniformity collapse | Infer a uniform polynomial-time algorithm from polynomial-size nonuniform circuits (P/poly) | Reject; require uniform construction |
| A3 | Restricted-model leakage | Transfer formula, monotone, bounded-depth, or proof-system-specific lower bound to general circuits without a theorem | Mark BLOCKED until a valid transfer is supplied |
| A4 | Encoding mismatch | Use different 3SAT encodings, malformed-string conventions, or input-length measures across reduction and lower bound | Require explicit polynomial-overhead translations and a fixed language |
| A5 | Reduction defect | Reduction is partial, incorrect on yes/no instances, or has no polynomial output-size/runtime bound | Reject the reduction bridge |
| A6 | Runtime-only proof | Show polynomial runtime but not total correctness, or correctness without a single global polynomial bound | Keep positive route unproved |
| A7 | Parameter trap | Treat FPT time f(k)n^d as polynomial in n without bounding f(k(n)) | Require substitution and explicit growth bound |
| A8 | Padding/subsequence trap | Hide hard instances on a sparse set of lengths or use padding to alter the target length without tracking overhead | Preserve exact length quantifier and prove transfer |
| A9 | Circuit simulation gap | Invoke TM-to-circuit simulation without fixing machine model, time bound, output semantics, and circuit basis | Require a model-specific construction and size derivation |
| A10 | Proof-complexity quantifier error | Infer no polynomially bounded proof system from one system's lower bound | Reject; universal quantification over Cook–Reckhow systems is required |
| A11 | Formalization drift | Lean proves an abstract predicate or stronger/weaker statement than the intended concrete encoded 3SAT claim | Require statement-fidelity mapping and dependency/axiom audit |
| A12 | Experimental overreach | Promote bounded SAT results, random samples, benchmark performance, or finite circuit searches to an unrestricted theorem | Reject as evidence of a universal theorem |
| A13 | Barrier fallacy | Treat relativization, natural-proofs, or algebrization barriers as proof that P vs NP is impossible | Reject; barriers constrain proof techniques, not the truth of the statement |
| A14 | Contradictory-branch contamination | Quietly discard P=NP or P!=NP route, or combine incompatible assumptions without labeling them | Keep both branches and label conditional assumptions |
| A15 | Composition arithmetic error | Compose polynomial reductions/simulations without bounding intermediate output length and constants/exponents | Recompute the composed bound |
| A16 | Oracle-world overreach | Use relativized worlds to conclude the unrelativized problem has either answer | Restrict conclusion to the oracle-relative statement |

## Mandatory adversarial review protocol

For every candidate theorem or implication:

1. **Freeze the statement.** Record object domain, encoding, size measure, quantifiers, hypotheses, and conclusion.
2. **Negate or weaken it.** Identify the smallest countermodel or boundary case that would invalidate the proposed inference.
3. **Attack every bridge.** Check reduction correctness, totality, output length, uniformity, model translation, and parameter loss.
4. **Separate theorem from evidence.** Distinguish a proof, a formalized conditional, a computational certificate, a finite experiment, and a literature assertion.
5. **Attempt independent reconstruction.** A reviewer who did not author the proof sketch reconstructs the implication from its stated dependencies.
6. **Record failure honestly.** Preserve counterexamples, failed checks, and unresolved assumptions as first-class evidence.
7. **Gate state changes.** Only a reviewed proof of the exact statement may be marked PROVED_LEMMA. Passing software tests is never sufficient.

## Branch-specific attack requirements

### Positive branch: P = NP

A candidate must provide one fixed deterministic machine M and one global polynomial p such that for every input x:
- M halts within p(|x|);
- M accepts exactly the valid encodings of satisfiable 3CNF formulas;
- M rejects unsatisfiable formulas and malformed encodings according to the frozen language definition.

Adversarial reviewers must test worst-case behavior, adversarial formula families, malformed inputs, reduction composition, and whether a claimed heuristic has been mistaken for a total decider. Average-case or benchmark speed is not a worst-case polynomial bound.

### Negative branch: P != NP

A circuit route must state a lower bound against all circuits in the declared unrestricted basis for the fixed language/encoding. The D8-T2 sufficient target has the form:

For every integer k >= 1, there exists N_k such that for every n >= N_k, every circuit computing the length-n characteristic slice of the encoded 3SAT language has size greater than n^k.

The route must also establish the model-specific polynomial-time-to-circuit bridge and the NP-completeness/reduction transfer. A restricted class result, one fixed exponent, or infinitely-often hardness is not silently substituted for this target.

The proof-complexity route must distinguish a lower bound for a particular proof system from the universal statement that no Cook–Reckhow proof system is polynomially bounded.

## Evidence schema

Each attack record must include:
- stable attack ID and target theorem ID;
- exact statement/version under attack;
- assumptions and model;
- attack construction or counterexample;
- expected versus observed outcome;
- reproducibility instructions and tool/version provenance;
- proof impact and affected dependencies;
- reviewer and review state;
- disposition: `COUNTEREXAMPLE`, `BLOCKED`, `CONDITIONAL_LEMMA`, `NO_PROGRESS`, or `PROVED_LEMMA` (only after proof review).

## Promotion gates

- **Candidate → Under adversarial review:** exact statement and dependencies are frozen.
- **Under review → Survived current attacks:** all registered attacks have dispositions; this is not proof.
- **Survived attacks → Proof review:** complete proof artifact and independent reconstruction are available.
- **Proof review → PROVED_LEMMA:** exact statement checked, assumptions explicit, no unreviewed gaps, and formal evidence audited where applicable.

No automated transition may promote a mathematical claim. The status "survived current attacks" must never be rendered as "proved".

## Limitations and next work

This D9 register currently defines attacks and machine-checkable governance invariants. It does not execute a theorem prover, search all counterexamples, independently verify literature, or certify mathematical validity. Next, connect each attack to concrete D8 theorem IDs and route IDs, then implement route-specific adversarial fixtures and Lean statement-fidelity checks.

**No P=NP or P!=NP result is claimed by D9.**
