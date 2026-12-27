# P versus NP — D3 Unbounded Route Portfolio

**Artifact:** `IMIA-PVNP-D3-001`  
**Status:** Proposed literature-grounded research map  
**Claim state:** `PROPOSED`  
**Resolution:** Open; neither P = NP nor P != NP is claimed.

## 1. Purpose and acceptance rule

D3 compares candidate research routes against the exact D1 target: determine whether standard deterministic polynomial time equals nondeterministic polynomial time. A route is not accepted merely because it yields a lower bound, a fast algorithm on a benchmark, or a theorem in a restricted model.

Every route must identify (i) its actual theorem target, (ii) the model and quantifiers, (iii) the strongest established result relevant here, (iv) the missing bridge to unrestricted 3SAT/P versus NP, (v) assumptions and known barriers, and (vi) a falsification test. A bridge is a theorem to be proved, not a narrative analogy.

## 2. Route portfolio

### R1 — Uniform algorithmic route (positive branch)

**Target.** Construct one deterministic algorithm deciding every 3CNF instance, with a single worst-case polynomial bound valid for all input lengths. By D1, this is equivalent to P = NP.

**Known useful territory.** Algorithms for bounded treewidth/pathwidth, bounded-width formulas, restricted incidence graphs, parameterized SAT, and instances with certified structural decompositions can be polynomial or fixed-parameter tractable under their stated parameters. These results are valuable algorithmic tools and can identify structural features worth exploiting.

**Unrestricted bridge.** Prove that every 3CNF input admits a decomposition/parameter bound that keeps the complete algorithm polynomial, or devise a different uniform mechanism that handles instances with no such restriction. A bound of the form f(k)n^c is not polynomial in n when k is unbounded unless f(k) is itself controlled by a proved polynomial in n for all inputs.

**Failure modes.** Hidden parameter dependence; exponential dependence on width/treewidth/backdoor size; average-case or distributional guarantees; heuristic branching without worst-case bound; nonuniform advice; incomplete accounting for preprocessing and arithmetic.

**Falsification.** Generate adversarial families with growing structural parameter; prove lower bounds for the proposed algorithm's own runtime where possible; audit every parameter in the theorem statement.

### R2 — Unrestricted circuit lower-bound route (negative branch)

**Target.** Prove that 3SAT's characteristic function requires superpolynomial-size unrestricted Boolean circuits (or establish another lower bound directly excluding every deterministic polynomial-time machine). A polynomial-time algorithm yields polynomial-size circuits, so a sufficiently strong unrestricted circuit lower bound would imply P != NP.

**Known barriers.** Relativization: Baker, Gill, and Solovay constructed oracles with opposite P/NP outcomes, ruling out relativizing resolutions. Natural proofs: Razborov and Rudich show, under a cryptographic hardness assumption, that natural properties cannot establish superpolynomial general-circuit lower bounds. Algebrization: Aaronson and Wigderson show that a broad class of algebraizing techniques is insufficient for P versus NP.

**Unrestricted bridge.** The lower bound must apply to the full circuit model at each relevant input length, with explicit uniformity/nonuniformity conventions and a quantitative bound that exceeds every polynomial. A lower bound for AC0, ACC, monotone circuits, formulas, bounded depth, bounded fan-in variants, or another restricted family does not suffice without a proved simulation/containment bridge in the needed direction.

**Failure modes.** Restricted-model leakage; a proof method that relativizes/algebrizes; a natural proof under the relevant pseudorandomness assumption; a lower bound only for infinitely many lengths when the quantified implication is not carefully stated; confusing circuit lower bounds for a different function/class with 3SAT.

**Falsification.** State the circuit basis, fan-in, depth, size, and input-length quantifiers explicitly; test whether the proof survives oracle relativization and algebraic relativization; classify whether its property is constructive, large, and useful in the Razborov–Rudich sense.

### R3 — Proof-complexity route (negative branch; stronger target possible)

**Target.** Establish proof-size lower bounds for propositional tautologies in a specified proof system, or investigate the stronger statement that no polynomially bounded Cook–Reckhow proof system exists.

**Known implication.** A polynomially bounded Cook–Reckhow proof system exists if and only if NP = coNP. Therefore, proving that no such system exists would establish NP != coNP, which implies P != NP. This target is stronger than P != NP. By contrast, proving superpolynomial lower bounds for one named proof system (for example, resolution) does not rule out a different polynomially bounded proof system and does not by itself separate P from NP.

**Unrestricted bridge.** Either prove a lower bound against every polynomial-time-decidable, polynomially bounded proof system (with the correct quantifiers), or establish an independently valid reduction from the target P-vs-NP statement to the particular proof-system lower bound. Do not treat a lower bound for one proof system as universal.

**Failure modes.** System-specific lower bound promoted to all systems; confusing proof length with proof verification time; encoding-sensitive statements; unproved proof-system simulation; assuming NP != coNP is equivalent to P != NP (it is not known to be equivalent).

**Falsification.** For each claimed lower bound, name the proof system and its verifier; search for simulation results and alternate systems; verify whether the theorem quantifies over all systems or only one.

### R4 — Communication complexity and lifting route

**Target.** Derive lower bounds for a communication problem and transfer them through a lifting theorem to a circuit/formula/proof model relevant to 3SAT.

**Known useful territory.** Communication complexity and lifting theorems can convert query/communication lower bounds into lower bounds for particular computational models, under explicit gadget and model hypotheses. These methods have produced strong restricted-model results and can supply intermediate lemmas.

**Unrestricted bridge.** Specify the exact lifted model and prove that its lower bound excludes unrestricted polynomial-time algorithms for 3SAT. The lifting theorem's conclusion must match the target model; a bound for decision trees, formulas, restricted circuits, or a proof system is not automatically a general-circuit lower bound.

**Failure modes.** Wrong gadget parameters; model mismatch; losing factors in the lifting relation; target function not representing 3SAT; relying on a restricted class without an embedding/simulation theorem.

**Falsification.** Write the lifting theorem with all parameters and hypotheses; independently verify gadget properties; trace the resulting lower bound to the precise target model and quantify every loss.

### R5 — Diagonalization and oracle-based route

**Target.** Diagonalize against candidate polynomial-time machines or use oracle constructions to separate complexity classes.

**Established limitation.** Baker–Gill–Solovay's relativization result gives oracles A and B with P^A = NP^A and P^B != NP^B. Thus a proof technique that relativizes cannot resolve the unrelativized P versus NP question.

**Unrestricted bridge.** Any successful diagonalization must exploit details of ordinary computation in a way that demonstrably fails to relativize; it must still cover every deterministic polynomial-time machine without assuming oracle access or changing the target model.

**Failure modes.** A diagonal construction that relativizes; time-hierarchy separation of classes not aligned with P and NP; a machine enumeration argument whose resource overhead defeats the desired bound; accidentally proving a relativized or different separation.

**Falsification.** Form the oracle version of each key lemma. If the proof remains valid for arbitrary common oracles, it cannot settle P versus NP. Explicitly identify the non-relativizing step and prove it is sound in the ordinary model.

### R6 — Algebraic/geometric and structural complexity route

**Target.** Use algebraic complexity, representation theory, symmetry, or geometric obstructions to prove a lower bound for a model connected to Boolean computation.

**Known useful territory.** Algebraic formulations and symmetry-restricted lower bounds provide structured mathematical settings and may evade some elementary combinatorial limitations. Aaronson–Wigderson's algebrization framework warns that many arithmetization-based techniques remain insufficient for P versus NP.

**Unrestricted bridge.** Prove that the algebraic object faithfully encodes the relevant 3SAT computation and that the obstruction applies to unrestricted Boolean circuits or polynomial-time Turing machines. Remove symmetry restrictions only by a theorem, not by analogy.

**Failure modes.** Lower bound applies only to a restricted representation; orbit-closure or representation-theoretic obstruction fails to separate the unrestricted target; technique algebrizes; hidden assumptions about field, characteristic, or representation size.

**Falsification.** Record field/characteristic, representation class, symmetry assumptions, and encoding overhead. Test whether the claimed implication survives removal of each restriction.

### R7 — Algorithmic lower-bound interaction (meta-route)

**Target.** Combine improved algorithms with lower-bound arguments, potentially using the algorithmic method to establish circuit lower bounds for a restricted class.

**Illustrative established progress.** Ryan Williams proved NEXP is not contained in ACC, a significant lower bound for a restricted circuit class. It is not an NP versus P separation: NEXP is larger than NP, while ACC is much smaller than general polynomial-size circuits.

**Unrestricted bridge.** A new theorem must move both dimensions to the actual target: from NEXP to NP (or a reduction preserving the relevant hardness) and from ACC to unrestricted polynomial-size circuits, or otherwise directly establish the required 3SAT bound. Neither transition follows from the Williams result alone.

**Failure modes.** Treating NEXP not-in-ACC as NP not-in-P/poly; treating restricted circuit lower bounds as general; omitting reductions and parameter losses.

**Falsification.** Put source and target classes on every theorem edge; reject any route whose class inclusion/reduction direction does not imply the desired separation.

## 3. Cross-route barrier audit

| Barrier / audit | What it rules out | What it does not say |
|---|---|---|
| Relativization | Proofs that relativize cannot settle P vs NP in either direction. | P vs NP is not thereby unprovable; non-relativizing proofs remain possible. |
| Natural proofs | Under the stated cryptographic hardness assumption, natural properties cannot prove superpolynomial lower bounds for general circuits. | It does not rule out all circuit lower-bound methods or all assumptions. |
| Algebrization | Algebrizing proof techniques are insufficient for P vs NP. | It does not rule out all algebraic reasoning; the classification is about the formal algebrization framework. |
| Restricted model | A theorem confined to a subclass does not imply a general lower bound without a bridge. | Restricted-model results are not useless; they can be intermediate lemmas. |
| Bounded computation | Finite experiments do not prove an asymptotic theorem over all input lengths. | Experiments can refute candidate algorithms and guide conjectures. |

## 4. Portfolio decision and sequencing

1. Maintain R1 and R2 as the two direct resolution branches; neither is privileged by the planner.
2. Treat R3–R7 as intermediate-theorem routes. Each must name the exact bridge obligation before work is funded or a claim is advanced.
3. For each candidate lemma, attach primary literature, formal assumptions, model definition, and a red-team attempt to break the implication.
4. Prefer a theorem with a short, explicit bridge to the D1 target over a numerically impressive result with no bridge.
5. Only after mathematical proof and statement-fidelity review should the exact theorem be formalized in Lean. Rust tooling may validate artifacts and experiments but cannot substitute for the proof.

## 5. ResearchOS claim-state controls

- Every route in this document is `PROPOSED`, not `SUPPORTED` or `VALIDATED`.
- Literature statements are evidence about prior results, not evidence that a new route succeeds.
- Preserve both P = NP and P != NP branches.
- No finite benchmark, restricted-model theorem, or merged software PR may promote the target claim.
- Record failed routes, counterexamples, assumptions, and exact source versions.
- Independent complexity-theory review is required before changing any route's status.

## 6. Primary references

1. T. Baker, J. Gill, and R. Solovay, “Relativizations of the P =? NP Question,” *SIAM Journal on Computing* 4(4), 431–442 (1975), DOI: [10.1137/0204037](https://doi.org/10.1137/0204037).
2. A. A. Razborov and S. Rudich, “Natural Proofs,” *Journal of Computer and System Sciences* 55(1), 24–35 (1997), DOI: [10.1006/jcss.1997.1494](https://doi.org/10.1006/jcss.1997.1494).
3. S. Aaronson and A. Wigderson, “Algebrization: A New Barrier in Complexity Theory,” *ACM Transactions on Computation Theory* 1(1), Article 2 (2009), DOI: [10.1145/1490270.1490272](https://doi.org/10.1145/1490270.1490272).
4. R. Williams, “Non-uniform ACC Circuit Lower Bounds,” *Journal of the ACM* 61(1), Article 3 (2014), DOI: [10.1145/255990p]. **Bibliographic identifier requires verification before treating this entry as canonical; use the author’s publication page or the published JACM record.**
5. R. Ryan Williams, “Why Are Circuit Lower Bounds So Difficult?” *ACM SIGLOG News* 4(3) (2017), a survey/contextual reference: https://web.cs.umass.edu/~immerman/pub/RyanWilliams7-1-17.pdf.

The portfolio deliberately records the Williams bibliographic item as needing verification rather than silently relying on a potentially malformed DOI. The theorem-scope statement is included as a route illustration and must be cross-checked against the original paper during expert review.

## 7. Acceptance status

D3 is a research map, not a proof. It is acceptable as a planning artifact only if every route records its actual scope and missing bridge, the barrier qualifications are preserved, and no route is represented as a solution. All mathematical obligations remain open.
