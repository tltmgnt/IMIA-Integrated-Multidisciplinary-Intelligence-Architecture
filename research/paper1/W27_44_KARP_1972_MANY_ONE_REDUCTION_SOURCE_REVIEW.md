# W27.44 — Karp (1972): polynomial-time many-one reductions and complete problems

## Objective

Bind Richard M. Karp's original 1972 chapter, *Reducibility Among Combinatorial Problems*, to the P versus NP source-provenance register. Preserve the precise reduction notion and the relationship to Cook's 1971 theorem.

## Bibliographic record

Richard M. Karp, “Reducibility Among Combinatorial Problems,” in Raymond E. Miller and James W. Thatcher (eds.), *Complexity of Computer Computations*, Plenum Press, 1972, pp. 85–103. DOI: [10.1007/978-1-4684-2001-2_9](https://doi.org/10.1007/978-1-4684-2001-2_9).

The reviewed scan reproduces the original chapter and identifies its original pagination and publication details. A later introductory note by Karp says he presented the work at an IBM symposium in April 1972.

## Exact framework

Karp works with languages over binary strings, \(\Sigma^*\), and defines:

- \(P\): languages recognizable in polynomial time by deterministic one-tape Turing machines.
- \(NP\): languages recognizable in polynomial time by nondeterministic one-tape Turing machines.
- \(\Pi\): functions \(f:\Sigma^*\to\Sigma^*\) computable in polynomial time.

**Definition 3 (polynomial-time many-one reduction).** \(L\leq_p M\) when there is an \(f\in\Pi\) such that
\[
f(x)\in M\quad\Longleftrightarrow\quad x\in L.
\]
This is a single polynomial-time computable mapping preserving membership, not an adaptive oracle/query procedure.

Karp also discusses encodings of combinatorial domains as binary strings. He notes the need for reasonable encodings and specifically stipulates binary rather than unary representation for positive integers. For problems over other countable domains, Lemma 2 requires a membership-preserving domain map whose encoded implementation is polynomial time.

## Theorem-level claims

1. **Theorem 2 (Cook, as stated by Karp):** If \(L\in NP\), then \(L\leq_p SAT\). Karp explicitly says Cook's 1971 paper stated a weaker notion of reducibility, but that Cook's proof supports the stronger many-one statement used in Karp's chapter.
2. **Definition 5:** A language \(L\) is polynomial complete iff (a) \(L\in NP\), and (b) \(SAT\leq_p L\).
3. **Theorem 3:** Either all complete languages are in \(P\), or none are; the former alternative holds iff \(P=NP\).
4. **Main Theorem:** All problems on Karp's list are complete under the stated framework. The list includes SAT, 0–1 integer programming, clique, set packing, node cover, set covering, feedback node/arc set, directed and undirected Hamilton circuit, 3-CNF satisfiability, chromatic number, exact cover, 3-dimensional matching, knapsack, job sequencing, partition, and max cut (21 listed problems).

Examples of explicit transformations include SAT to CLIQUE, CLIQUE to SET PACKING, CLIQUE to NODE COVER, and SAT to satisfiability with at most three literals per clause. The paper states that the listed problems are in NP and then provides membership-preserving reductions from SAT to them.

## Historical distinction from Cook 1971

Do not rewrite Cook's original Theorem 1 as if it verbatim used Karp's later mapping reduction. Cook's theorem was stated with a polynomial-time oracle/query-machine reduction to DNF tautologies. Karp's Theorem 2 explicitly records that Cook used a weaker reduction notion, and then asserts that Cook's proof supports the stronger polynomial-time many-one reduction to SAT. W27.43 records Cook's original formulation; this W27.44 record documents Karp's formulation and strengthening.

## What this establishes—and what it does not

The chapter establishes NP-completeness of the specified decision problems under its definitions, encodings, and reductions. It shows that a polynomial-time algorithm for any one complete problem would yield polynomial-time algorithms for all languages in NP.

It **does not** prove \(P=NP\), nor does it prove \(P\ne NP\). In particular, the existence of polynomial-time reductions and NP-completeness is not a lower-bound proof showing SAT or another complete problem is outside P. Karp's introduction expressly says the results strongly suggest, but do not imply, perpetual intractability.

## Provenance and integrity

- Source reviewed: [Karp chapter scan](https://www.cs.umd.edu/~gasarch/BLOGPAPERS/Karp.pdf).
- Publisher record: [Springer DOI](https://doi.org/10.1007/978-1-4684-2001-2_9).
- Exact locations reviewed: original pp. 87–89 for P, NP, polynomial mapping reductions and encodings; pp. 92–94 for Cook's theorem, completeness definition and equivalence with P=NP; pp. 94–100 for the Main Theorem and explicit reductions.
- Register status: `REVIEWED_CLAIM_SCOPED`.
- No local byte-for-byte archive is included; SHA-256 and local path remain null.
- No independent mathematical reproduction is claimed.
- No bounded computation is used or accepted as proof evidence.

## Repository acceptance

The source record is appended to `research/paper1/source-provenance/p-vs-np.json`. It is a primary-source review and provenance update, not a proof artifact. CI can validate repository structure and software checks only; it cannot certify the mathematical truth of P=NP or P≠NP.
