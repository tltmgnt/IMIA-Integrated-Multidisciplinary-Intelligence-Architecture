# W27.45 — Cook–Karp reduction bridge: oracle form to many-one SAT reduction

## Purpose and claim boundary

This note formalizes the relationship between Cook's 1971 computation-encoding construction and Karp's 1972 polynomial-time mapping-reduction framework. It is a derivation from the two reviewed sources, not a new proof of P versus NP and not a claim that Cook's Theorem 1 was originally worded using Karp's later reduction notation.

## Definitions

Let \(L\subseteq\Sigma^*\) be recognized by a nondeterministic Turing machine \(M\) within a polynomial time bound \(q(n)\). Let \(SAT\) be the language of encodings of satisfiable Boolean formulas.

A polynomial-time many-one reduction from \(L\) to \(SAT\) is a total function \(f:\Sigma^*\to\{0,1\}^*\), computable in deterministic polynomial time, such that for every input \(x\),
\[
x\in L\quad\Longleftrightarrow\quad f(x)\in SAT.
\]

Cook's 1971 P-reduction is different: it is a polynomial-time query machine whose computation may ask membership questions to an oracle for a target language. A query machine can adapt later queries to earlier oracle answers. A many-one reduction is a single precomputed output string and has no adaptive oracle interaction.

## Computation-encoding construction

Cook's proof constructs, from the fixed machine \(M\), its polynomial time bound, and input \(x\), a conjunctive-normal-form formula \(A_{M,x}\) encoding an accepting computation tableau. The construction is arranged so that
\[
A_{M,x}\text{ is satisfiable}
\quad\Longleftrightarrow\quad
M\text{ has an accepting computation on }x
\quad\Longleftrightarrow\quad
x\in L.
\]

The formula expresses a legal bounded computation: initial configuration, local transition consistency, and an accepting final configuration. The machine and its polynomial time bound are fixed for the language; the input-dependent formula is generated in polynomial time and has polynomial length. This is the crucial uniformity/size condition. A mere existence statement for a satisfying assignment would not suffice; the reduction requires an effective polynomial-time map from every input.

Define
\[
f_M(x)=\langle A_{M,x}\rangle.
\]
Then the displayed equivalence gives
\[
x\in L\iff f_M(x)\in SAT.
\]
Since the encoding is computed in polynomial time and has polynomial output length, \(f_M\) is a polynomial-time many-one reduction. Thus every language recognized in nondeterministic polynomial time reduces to SAT under the mapping-reduction definition used by Karp.

## How this relates to Cook's oracle formulation

Cook's 1971 paper defines P-reducibility using a polynomial-time query machine with an oracle for DNF tautology. In the proof's orientation, the computation formula \(A_{M,x}\) is satisfiable exactly when \(M\) accepts; its negation \(\neg A_{M,x}\) is a DNF tautology exactly when \(M\) does not accept. The oracle machine can therefore invert the oracle's yes/no answer to decide acceptance.

That oracle description and the direct map \(x\mapsto A_{M,x}\) are logically related through the same computation encoding, but their reduction definitions differ. The map to SAT is a consequence of the explicit formula construction and is the stronger mapping statement Karp records in his 1972 discussion of Cook's theorem. The provenance record must not rewrite Cook's Theorem 1 as though its printed statement used Karp's Definition 3.

## Logical dependency ledger

1. **Machine hypothesis:** \(M\) recognizes \(L\) nondeterministically within polynomial time.
2. **Encoding lemma:** for each \(x\), construct \(A_{M,x}\) in deterministic polynomial time.
3. **Correctness lemma:** \(A_{M,x}\) is satisfiable iff \(M\) accepts \(x\).
4. **Reduction conclusion:** \(f_M(x)=\langle A_{M,x}\rangle\) is a polynomial-time many-one reduction \(L\leq_p SAT\).
5. **Completeness consequence:** because \(SAT\in NP\), SAT is NP-complete under the many-one definition.
6. **No separation/equality consequence:** none of these steps proves \(SAT\notin P\), \(P\ne NP\), or \(P=NP\).

## Important technical qualifications

- **Uniformity:** one algorithm must generate \(A_{M,x}\) for arbitrary input \(x\); a separate nonuniform formula for each input is not a reduction.
- **Polynomial bound:** both construction time and output length must be polynomial in \(|x|\).
- **Encoding:** the formula encoding must be effectively parseable under the target SAT language's fixed encoding convention.
- **Correctness direction:** both implications are required. Showing only that accepted inputs yield satisfiable formulas is insufficient.
- **Machine dependence:** \(f_M\) depends on the fixed recognizer and its polynomial time bound; it is not one universal map independent of \(L\).
- **Oracle distinction:** Cook's query-machine definition allows adaptive oracle queries; many-one reduction does not.
- **No lower bound:** NP-completeness is a hardness-transfer property. It does not show that SAT lacks a polynomial-time algorithm.

## Source alignment

- Stephen A. Cook, “The Complexity of Theorem-Proving Procedures,” STOC 1971, pp. 151–158, DOI [10.1145/800157.805047](https://doi.org/10.1145/800157.805047). Reviewed original formulation: P-reducibility via query machines and Theorem 1; the paper describes the oracle interpretation and its complement orientation.
- Richard M. Karp, “Reducibility Among Combinatorial Problems,” 1972, pp. 85–103, DOI [10.1007/978-1-4684-2001-2_9](https://doi.org/10.1007/978-1-4684-2001-2_9). Reviewed mapping definition, NP-completeness criterion, and discussion of Cook's stronger proof implication.

## Acceptance status

- Classification: SOURCE-GROUNDED DERIVATION / REDUCTION BRIDGE, NOT A NEW THEOREM.
- Independent reproduction: NOT PERFORMED.
- Formal proof artifact: NOT PROVIDED.
- Bounded computation accepted as proof: false.
- P versus NP status: OPEN.
