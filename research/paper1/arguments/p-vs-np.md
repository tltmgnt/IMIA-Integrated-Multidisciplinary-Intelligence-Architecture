# P versus NP — unrestricted mathematical argument programme

Status: research analysis; no proof of equality or separation claimed.

For every L in NP there is a polynomial-time verifier R and polynomial witness bound such that w is in L iff some witness y is accepted. P is deterministic polynomial-time decision. P is contained in NP by a verifier that ignores y. Cook–Levin gives SAT NP-complete, so SAT in P implies P=NP; P=NP implies SAT in P. This is an exact reduction, not a proof.

## Unrestricted separation routes

1. Uniform circuit complexity: polynomial-time algorithms induce polynomial-size circuit families with uniformity. A lower bound against all relevant uniform families for SAT would imply separation. An unrestricted nonuniform circuit lower bound proves the stronger SAT not-in-P/poly statement and must not be confused with P!=NP.
2. Proof complexity: NP!=coNP implies no polynomially bounded propositional proof system proves all tautologies with polynomial-size proofs. A lower bound for one proof system alone does not establish this universal statement or P!=NP.
3. Relativization: oracle worlds with P=NP and with P!=NP show relativizing arguments alone cannot settle the unrelativized problem. This is a method barrier, not an impossibility theorem for all diagonalization.
4. Natural-proofs and algebrization: these barriers depend on formal method definitions and hardness assumptions. A successful proof must identify exactly why the relevant barrier does not apply.

PNP-01: preserve Cook's uniform Turing-machine classes and polynomial resource quantifiers.
PNP-02: every reduction must be total, polynomial-time, and preserve yes/no membership both ways.
PNP-03: separation must rule out every deterministic polynomial-time decider, not just selected algorithms or finitely many input lengths.
PNP-04: explain precisely why the proposed method escapes or invalidates relevant barrier assumptions.

Research avenues: find a structural invariant of verifier relations preserved by all polynomial-time reductions but unrealizable by deterministic polynomial-time deciders; prove lower-bound transfer with explicit quantifier order across proof systems; develop genuinely non-relativizing arithmetization/algebraic arguments while checking algebrization barriers; or provide an explicit deterministic polynomial-time SAT algorithm with a worst-case proof for all formulas. Finite benchmarks and empirical timing cannot discharge PNP-03.
