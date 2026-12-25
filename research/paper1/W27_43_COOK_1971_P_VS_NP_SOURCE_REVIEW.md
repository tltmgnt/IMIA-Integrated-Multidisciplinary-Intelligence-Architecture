# W27.43 — Cook (1971) primary-source review for P vs NP

**Source status:** `REVIEWED_CLAIM_SCOPED` for Cook's Theorem 1 and its computation-encoding proof.  
**Campaign status:** P vs NP remains open; no separation or equality is claimed.

## Bibliographic identity

Stephen A. Cook, “The Complexity of Theorem-Proving Procedures,” *Proceedings of the Third Annual ACM Symposium on Theory of Computing* (STOC '71), 1971, pp. 151–158. DOI: https://doi.org/10.1145/800157.805047.

The author-hosted original scan is available at https://www.cs.toronto.edu/~sacook/homepage/1971.pdf. A searchable Stanford-hosted transliteration was used as a text aid; its own footnote identifies it as a transcription by Tim Rohlfs, so it is not treated as the original artifact.

## Exact theorem reviewed

Cook's **Theorem 1** states: if a set (S) of strings is accepted by a nondeterministic Turing machine within polynomial time, then (S) is P-reducible to the set of DNF tautologies.

Cook defines P-reducibility by a polynomial-time query machine with an oracle for the target language. In the proof, for input (w), he constructs a conjunctive-normal-form formula (A(w)) such that:

[
A(w) 	ext{ is satisfiable} iff M 	ext{ accepts } w.
]

The construction encodes a polynomially bounded accepting computation (tape symbols, machine state, head position, initial configuration, legal transitions, and acceptance) and is computable in polynomial time. By De Morgan's laws, (
eg A(w)) is in DNF and is a tautology exactly when (w
otin S). The oracle reduction therefore uses the answer and its complement to decide membership in (S).

## Reduction-notion precision

The original paper's Theorem 1 is explicitly phrased using Cook's polynomial-time **oracle/query-machine** reduction to DNF tautologies. This record does not silently rewrite it as the later standard polynomial-time many-one statement “SAT is NP-complete.” The computation encoding is the core construction, but the exact theorem and reduction definition are preserved here.

## What this establishes—and what it does not

The theorem establishes a foundational hardness relationship: every language recognized in nondeterministic polynomial time can be decided with polynomial-time access to DNF-tautology queries.

It does **not** prove that tautology/SAT is outside deterministic polynomial time. Cook explicitly says in the paper that he provides no lower bound on the possible recognition times for tautologies (opening section, p. 151), and later treats the failure of a polynomial-time decision procedure as a conjectural breakthrough rather than a proved fact.

Therefore it establishes neither (P=NP) nor (P\ne NP).

## Integrity and reproduction

The original author-hosted scan was visually inspected on its first page and page 152, where Theorem 1 and the proof begin. The searchable Stanford transliteration was cross-checked for text. The original paper is an eight-page STOC proceedings article. No local byte-for-byte archive is included in this change, so no SHA-256 is asserted. This source review is not an independent reproduction.

The machine-readable source record is appended to `source-provenance/p-vs-np.json`.
