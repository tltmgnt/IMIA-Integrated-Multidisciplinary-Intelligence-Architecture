# P vs NP D8 — Intermediate Theorem Discovery

**Status:** theorem-discovery register; no new P-vs-NP theorem is claimed.

## Purpose and method

D8 converts D1–D7's route obligations into checkable theorem statements and proof programs. Each entry records a precise target, assumptions, proof route, dependency/bridge, failure modes, and a falsification or review test. The register distinguishes established textbook bridges from open targets and conditional implications. A proof sketch is not a proof certificate.

The fixed target language is 3SAT under the encoding specified by the D1/D2 artifacts. Polynomial means a single global bound (c n^d+c), for fixed constants independent of the input. Circuit size means number of fan-in-two AND/OR and NOT gates; input wires are not counted as gates. Any change of encoding or circuit basis requires an explicit polynomial-overhead translation.

## Discovery entries

### D8-T1 — Polynomial-time computation has polynomial-size circuits
**Class:** established bridge lemma (model-specific statement must be instantiated).

For a fixed deterministic Turing machine (M) running in time (T(n)\ge n), a standard configuration-unrolling construction yields, for each input length (n), a Boolean circuit (C_n) computing (M)'s output on all (n)-bit inputs, with size (O(T(n)^2)) under a conventional single-tape simulation. The construction and its overhead depend on the chosen machine model and encoding.

**Proof route:** encode each tape cell, head position, and state at each time step; compute the next configuration by local transition logic; unroll for (T(n)) steps; read the accepting/output bit.

**Bridge:** if (M) is a polynomial-time decider for 3SAT, then its length-(m) slice gives circuits of size (m^{O(1)}) for the encoded 3SAT characteristic function. This is the direction needed to derive P != NP from a sufficiently strong unrestricted circuit lower bound.

**Review obligations:** state the machine model, input encoding, output convention, and uniform construction algorithm. Do not silently transfer the single-tape bound to another model.

### D8-T2 — The quantifier strength required for a circuit route to P != NP
**Class:** established implication schema; target lower bound is open.

A sufficient target is: for every integer (k\ge 1), there exists (N_k) such that for every (n\ge N_k), every circuit (C) computing the 3SAT characteristic function on all encoded inputs of length (n) has size greater than (n^k) (with encoding-length conventions fixed consistently).

Together with D8-T1 and polynomial-time reductions, this excludes a polynomial-time 3SAT decider and hence excludes P=NP.

**Critical distinction:** a lower bound (>n^k) for one fixed (k), or a lower bound only for infinitely many lengths, does not by itself exclude all polynomial-size circuit families arising from a P algorithm. The quantifiers over every exponent and all sufficiently large lengths are material.

**Falsification/review:** search for hidden restriction to a circuit subclass, a subsequence of lengths, nonuniform promise inputs, or a size measure that is not polynomially equivalent to the declared basis.

### D8-T3 — Polynomial-time many-one reduction transfer
**Class:** established theorem schema; concrete reduction instantiation required.

If language (A\) is NP-hard under polynomial-time many-one reductions and (A\in P), then (P=NP). For each (L\in NP), use the reduction (f_L) with (x\in L\iff f_L(x)\in A), then run the polynomial-time decider for (A). The composition is polynomial because the reduction has polynomial running time and therefore polynomial output length.

**Bridge:** use the verified Cook–Levin/3SAT NP-completeness result for the exact 3SAT encoding adopted by this project. A formalization over an abstract NP-complete predicate is not, without instantiation, a formalization of the concrete encoded 3SAT language.

**Review:** verify totality, yes/no preservation, output-size bound, and encoding correspondence.

### D8-T4 — Polynomial bounds compose
**Class:** established arithmetic lemma.

If (f(n)\le a n^b+a) and (g(m)\le c m^d+c) for fixed nonnegative constants and the output length of the first computation is bounded by its running time, then the sequential composition has a polynomial bound obtained by substitution. This closes bookkeeping gaps in reduction and simulation chains; it does not establish correctness of either component.

**Review:** expose constants/exponents and avoid treating a per-instance bound as one uniform polynomial.

### D8-T5 — Restricted lower bounds need an explicit transfer theorem
**Class:** methodological theorem obligation; no generic transfer is assumed.

A lower bound for formulas, monotone circuits, bounded-depth circuits, restricted proof systems, or a communication model implies a lower bound for general circuits only when a theorem relates every general target object to the restricted model with controlled overhead, or when the target class is otherwise shown to be contained in the restricted class. In the absence of such a theorem, the restricted result does not settle the unrestricted target.

**Falsification:** construct or identify a target object outside the restricted class; audit every reduction/lifting hypothesis and parameter loss.

### D8-T6 — Proof-complexity route: universal versus system-specific lower bounds
**Class:** established conditional implication schema; required universal lower bound is open.

A Cook–Reckhow proof system is polynomially bounded if every tautology has a proof of size polynomial in its length. The statement that no Cook–Reckhow proof system is polynomially bounded implies NP != coNP; since P=NP implies NP=coNP, it also implies P != NP.

A lower bound for one particular proof system does not establish that no polynomially bounded proof system exists. The quantifier over all proof systems is essential.

**Review:** verify the proof-system definition, soundness and polynomial-time proof verification, and the exact universal quantifier.

### D8-T7 — Infinitely-often versus almost-everywhere lower bounds
**Class:** established quantifier audit.

A statement that a lower bound holds for infinitely many input lengths is weaker than a statement that it holds for all sufficiently large lengths. D8-T2 uses the latter form. A route relying on an infinitely-often result must provide an additional theorem that upgrades its length set or otherwise rules out polynomial-time computation.

**Falsification:** explicitly write the length quantifier and test whether the proof handles every sufficiently large length rather than an unbounded subsequence.

### D8-T8 — Parameterized running times and polynomial-time conclusions
**Class:** conditional arithmetic lemma.

An algorithm with running time (f(k)n^d) is polynomial in (n) on a parameterized family (k=k(n)) only if the composed factor (f(k(n))) is itself bounded by a polynomial in (n). For example, if (f(k)=2^k) and (k(n)\le c\log_2 n), then (f(k(n))\le n^c); if (k) is unrestricted or grows linearly, this conclusion does not follow.

**Review:** substitute the actual parameter-growth bound into the actual parameter function. FPT in (k) alone is not a polynomial-time algorithm for unrestricted inputs.

## Discovery status

| Entry | Status | What is still needed |
|---|---|---|
| T1 | Established bridge, model-specific instantiation pending | Exact TM/encoding construction and checked size bound |
| T2 | Open target | Unrestricted all-sufficiently-large-length lower bound for every exponent |
| T3 | Established schema | Concrete 3SAT reduction and encoding audit |
| T4 | Established arithmetic lemma | Formal constants/exponents for each composed chain |
| T5 | Transfer obligation | Route-specific lifting/embedding theorem |
| T6 | Conditional implication established; premise open | Universal lower bound over all proof systems |
| T7 | Established quantifier audit | Apply to each route's exact length set |
| T8 | Conditional arithmetic lemma | Route-specific parameter growth bound |

## ResearchOS evidence and state policy

Each candidate must retain: immutable statement ID/version; domain and encoding; quantifiers; assumptions; proof dependencies; source provenance; proof sketch; formalization status; counterexample/falsification plan; execution record; reviewer decision. Allowed outcomes are `PROVED_LEMMA`, `CONDITIONAL_LEMMA`, `COUNTEREXAMPLE`, `BLOCKED`, and `NO_PROGRESS`. A candidate remains unverified until a proof is independently checked against the intended statement.

Lean compilation can check a formalized statement relative to its imports and axioms; it does not automatically establish statement fidelity. Rust tests validate executable behavior, not theorem truth. Finite SAT experiments can falsify a bounded conjecture or generate candidates but cannot establish the unrestricted claims above.

## Next work

1. Instantiate T1 for the repository's declared machine and 3SAT encoding, including an independently checked circuit-size derivation.
2. Formalize T3/T4 with explicit polynomial-bound composition and a concrete 3SAT reduction boundary.
3. Attack T2's quantifiers and encoding assumptions with adversarial review before attempting any restricted-model lower-bound route.
4. Connect every D7 route to one or more D8 entries, marking missing transfer lemmas rather than silently assuming them.

**No P=NP or P!=NP result is claimed by D8.**
