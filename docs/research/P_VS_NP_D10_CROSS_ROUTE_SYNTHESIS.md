# P versus NP D10 — Cross-Route Synthesis

**Artifact:** IMIA-PVNP-D10-001  
**Status:** synthesis register; research routes remain open  
**Claim state:** PROPOSED  
**Solution claim:** false

## Frozen target and quantifier normalization

The shared negative-branch target is the unrestricted circuit lower bound for the fixed encoded 3SAT characteristic function, using fan-in-two AND2/OR2 and NOT gates and gate-count size. D7 states the bound with the additional constant: for every integer `k >= 1` and every real `c > 0`, eventually every length-`n` circuit has size greater than `c(n+1)^k`. D8/D10 use the canonical form: for every integer `k >= 1`, eventually every length-`n` circuit has size greater than `n^k`.

These forms are equivalent under the same circuit model and encoding. D7 implies the canonical form by setting `c = 1`. Conversely, for fixed `k,c`, apply the canonical form at exponent `k+1`; since `(n+1)^k <= 2^k n^k` for `n >= 1`, any `n > c 2^k` gives `n^(k+1) > c(n+1)^k`. The threshold is increased to satisfy both the canonical theorem's threshold and this arithmetic bound. This is a quantifier normalization, not evidence that the lower-bound theorem is true.

## Purpose

D10 connects the seven independent D7 workstreams to the eight D8 theorem/bridge entries and the sixteen D9 adversarial attacks. It identifies reusable proof obligations, route-specific transfer requirements, and incompatible assumptions. It is a dependency and review map—not a proof, proof search result, or theorem-resolution claim.

## Synthesis rules

1. A shared theorem schema is reusable only after its model, encoding, hypotheses, and quantifiers are instantiated for the receiving route.
2. R1 (uniform polynomial-time 3SAT algorithm) and R2 (unrestricted circuit lower bound) are opposing resolution branches. They may share audited definitions and bridge lemmas, but evidence for one branch must not be silently imported as an assumption into the other.
3. R3 requires a universal quantifier over all Cook–Reckhow proof systems for the stronger proof-complexity target. A lower bound for one system does not satisfy it.
4. R4 and R6 require explicit transfer from restricted communication/algebraic/geometric models to unrestricted Boolean circuits or Turing machines.
5. R5 oracle and relativization observations are diagnostics. Oracle-relative separations do not themselves settle the unrelativized question.
6. R7 is a class/translation audit; results such as NEXP versus ACC do not become NP versus P without a valid class-preserving reduction.
7. No matrix edge, test pass, route agreement, or synthesis score promotes a mathematical claim.

## Route-to-theorem synthesis

| Route | Main theorem/bridge links | Adversarial links | Cross-route role | Current status |
|---|---|---|---|---|
| R1 Uniform algorithm | T1, T3, T4, T8 | A2, A4–A7, A11, A14, A15 | Positive branch; must produce one total deterministic decider with one global polynomial bound | OPEN; no candidate algorithm |
| R2 Unrestricted circuits | T1, T2, T3, T4, T7 | A1–A4, A6, A8, A9, A11–A15 | Negative branch; all circuits, every exponent, all sufficiently large lengths | OPEN; no unrestricted lower bound |
| R3 Proof complexity | T6, T3, T4 | A5, A10, A11, A13, A15 | Potential stronger route through universal proof-system lower bounds | OPEN; no universal lower bound |
| R4 Communication/lifting | T5, T7, T3, T4, T8 | A3–A8, A11, A15 | Candidate source of lower bounds only after concrete lifting and target transfer | EXPLORATORY; no instantiated lifting |
| R5 Diagonalization/oracles | T1, T2, T3, T4 | A4, A11, A13, A16 | Search for a sound non-relativizing step; oracle results constrain methods | OPEN; no non-relativizing lemma |
| R6 Algebraic/geometric/structural | T5, T2, T3, T4, T7 | A3–A8, A11–A13, A15 | Structural obstruction route requiring faithful unrestricted transfer | OPEN; no unrestricted transfer |
| R7 Algorithm/lower-bound interaction | T1–T5, T7, T8 | A2–A9, A11–A16 | Audits class inclusions, reductions, advice, uniformity, and simulation overhead | OPEN; no target-class reduction |

## Shared obligations and transfer gates

- **G1 — Frozen target:** one fixed 3SAT language, binary encoding, malformed-input convention, circuit basis, and size measure. Applies to R1/R2 and any transferred route.
- **G2 — Uniform computation bridge:** machine model, input/output conventions, total correctness, and explicit polynomial time-to-circuit construction. D8-T1 is an established bridge schema with model-specific instantiation still required.
- **G3 — Reduction bridge:** totality, yes/no preservation, runtime, output length, and concrete encoding. D8-T3 is a schema, not a completed concrete transfer.
- **G4 — Unrestricted lower-bound quantifiers:** every exponent and every sufficiently large input length, for every circuit in the fixed unrestricted model. D8-T2 remains open.
- **G5 — Proof-system universality:** exact Cook–Reckhow definition and quantification over every eligible system. D8-T6 is conditional; its premise remains open.
- **G6 — Restricted-model transfer:** explicit embedding/lifting theorem, hypotheses, parameter losses, and coverage of unrestricted target objects. D8-T5 remains open.
- **G7 — Length and parameter control:** distinguish infinitely-often from almost-everywhere claims and substitute the actual parameter-growth function into every runtime bound. D8-T7 is a quantifier audit; D8-T8 is conditional.
- **G8 — Formal statement fidelity:** formal declarations must encode the intended language, model, hypotheses, and quantifiers; kernel checking alone does not validate the intended interpretation.

## Compatibility and conflict register

| Pair / cluster | Reusable material | Prohibited inference |
|---|---|---|
| R1 ↔ R2 | Frozen language, encoding, machine/circuit definitions, simulation lemmas | Treating both opposing conclusions as jointly established; using a candidate algorithm as if it refuted a lower bound without checking its global bound |
| R2 ↔ R4/R6 | Circuit model and target-size conventions | Restricted lower bound implies unrestricted lower bound without a transfer theorem |
| R3 ↔ R2 | NP-completeness definitions, reductions, proof-system encodings | One proof system lower bound implies a universal lower bound over all systems |
| R5 ↔ all routes | Relativization and barrier audits | Oracle-world separation or a barrier implies the classical theorem or its impossibility |
| R7 ↔ all routes | Class inclusion, advice, uniformity, reduction and simulation ledgers | NEXP/ACC or nonuniform results automatically imply NP/P separation |

## ResearchOS evidence protocol

Each route-theorem edge is recorded as one of: `ESTABLISHED_SCHEMA`, `CONDITIONAL`, `OPEN`, or `BLOCKED`. Each edge must carry a statement identifier, assumptions, model/encoding, quantifier obligations, source evidence, falsification attacks, and an owner/workstream. An edge may be marked established only for the exact stated schema; this does not establish a concrete target theorem.

Permitted workstream outcomes remain `PROVED_LEMMA`, `CONDITIONAL_LEMMA`, `COUNTEREXAMPLE`, `BLOCKED`, and `NO_PROGRESS`. D10 itself remains `PROPOSED`. Promotion requires the D9 gates, complete proof artifact, independent reconstruction, exact statement review, explicit assumptions, and formal evidence audit where applicable.

## Acceptance criteria

- All seven D7 routes are represented exactly once.
- All eight D8 theorem/bridge entries are represented and their open/conditional status is preserved.
- All sixteen D9 attack identifiers are represented; route-to-attack and attack-to-route links are reciprocal.
- D10 route identifiers map to D7 workstreams, theorem identifiers map to D8 entries, and attack identifiers map to D9 entries.
- The D7 constant-strengthened lower-bound quantifiers and D8 canonical quantifiers are explicitly normalized with both implications documented.
- Opposing R1/R2 branches remain distinct.
- R3 universal proof-system quantifier and R4/R6 transfer requirements remain explicit.
- No route is marked proved; no automatic promotion is enabled.
- Tests validate graph coverage and reject unsupported status promotion.

## Limitations and conclusion

D10 organizes existing research obligations and exposes cross-route dependencies. It does not discover a new theorem, establish a new reduction, instantiate a lifting theorem, execute independent proof work, or resolve P versus NP. **No P=NP or P≠NP result is claimed.**


## Identifier coverage index

- **D8 theorem/bridge entries:** D8-T1, D8-T2, D8-T3, D8-T4, D8-T5, D8-T6, D8-T7, D8-T8.
- **D9 adversarial attacks:** A1, A2, A3, A4, A5, A6, A7, A8, A9, A10, A11, A12, A13, A14, A15, A16.
