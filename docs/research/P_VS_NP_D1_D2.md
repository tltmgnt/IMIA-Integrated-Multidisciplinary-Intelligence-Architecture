# P versus NP — D1 Claim Specification and D2 Proof-Obligation Graph

**Artifact:** \`IMIA-PVNP-D1-D2-001\`  
**Status:** Proposed and intentionally incomplete  
**Claim state:** \`PROPOSED\`  
**Solution claim:** None

## 1. Official target and status

The Clay Mathematics Institute's official problem description asks whether every language accepted by a nondeterministic polynomial-time algorithm is also accepted by a deterministic polynomial-time algorithm. It defines the classes using Turing machines and polynomial-time checking relations. The official page lists P versus NP as an open Millennium problem.

Sources:
- Stephen Cook, [The P versus NP Problem — official Clay problem description](https://www.claymath.org/wp-content/uploads/2022/06/pvsnp.pdf).
- [Clay Mathematics Institute — P vs NP](https://www.claymath.org/millennium/p-vs-np/).

This artifact fixes a binary finite-string encoding and uses standard polynomial-time many-one reductions. Changing among standard polynomially equivalent deterministic Turing-machine conventions does not alter the class-equality question.

## 2. D1 — precise claim and quantifiers

Let \(P\) be the class of languages decided by deterministic Turing machines in worst-case time \(n^k+k\) for some fixed \(k\). Let \(NP\) be the class decided by nondeterministic polynomial-time Turing machines, equivalently by deterministic polynomial-time verifiers with polynomially bounded witnesses.

The target is:

\[
\boxed{\mathbf P \stackrel{?}{=} \mathbf{NP}}
\]

The inclusion \(\mathbf P\subseteq\mathbf{NP}\) is known. The unresolved direction is whether \(\mathbf{NP}\subseteq\mathbf P\).

### NP-complete anchor

Fix 3SAT under a standard binary encoding. By Cook–Levin and the standard reduction to 3CNF, 3SAT is NP-complete under polynomial-time many-one reductions. Consequently:

\[
\mathbf P=\mathbf{NP}
\quad\Longleftrightarrow\quad
\text{3SAT}\in\mathbf P.
\]

The equivalence must retain polynomial composition overhead: if every NP language reduces to 3SAT in polynomial time and 3SAT has a polynomial-time decider, every NP language has a polynomial-time decider.

### Positive branch: P = NP

A complete positive resolution can be expressed as the existence of one deterministic Turing machine \(M\) and constants \(c>0\), \(k\geq1\), such that for every encoded 3CNF input \(x\):

\[
\exists M,c,k\;\forall x:\quad
T_M(x)\leq c(|x|+1)^k
\quad\land\quad
[M(x)=1\iff x\text{ is satisfiable}].
\]

The algorithm must be uniform. The correctness and runtime proofs must cover every input length and every valid or invalid encoding. Every subroutine, data structure, arithmetic operation, and parsing step must be included in the bound.

### Negative branch: P ≠ NP

A complete negative resolution can be expressed as:

\[
\forall M\in\mathrm{DTIME}(n^{O(1)}),\quad
L(M)\ne\mathrm{3SAT}.
\]

Equivalently, for every deterministic machine that decides a language in polynomial time, there is an input on which it does not decide 3SAT correctly.

Possible sufficient routes include:
- A superpolynomial deterministic time lower bound for 3SAT in the unrestricted standard model.
- A superpolynomial lower bound for unrestricted Boolean circuit families computing the 3SAT characteristic function. A deterministic polynomial-time algorithm induces polynomial-size circuits, so such a lower bound would exclude P.

A lower bound for a restricted circuit or proof system is not enough unless a separately proved simulation theorem transfers it to the unrestricted target.

## 3. D2 — proof-obligation graph

The machine-readable graph is in [\`P_VS_NP_PROOF_OBLIGATION_GRAPH.json\`](P_VS_NP_PROOF_OBLIGATION_GRAPH.json).

\`\`\`mermaid
flowchart TD
  E[Fix binary encoding and input length] --> K[Record P subset NP and 3SAT NP-completeness]
  K --> EQ[Prove P = NP iff 3SAT in P]
  E --> PA[Positive: construct uniform 3SAT decider]
  PA --> PT[Prove correctness and uniform polynomial bound]
  E --> NB[Negative: exclude every polynomial-time decider]
  E --> CB[Alternative negative route: unrestricted circuit lower bound]
  NB --> BA[Audit model, encoding, nonuniformity and barriers]
  CB --> BA
  EQ --> SF[Independent statement-fidelity review]
  PT --> SF
  NB --> SF
  SF --> LF[Lean formalization and kernel verification]
\`\`\`

### Known foundation versus open work

| ID | Obligation | State |
|---|---|---|
| PVNP-O-001 | Encoding and input-length conventions | Known/routine foundation |
| PVNP-O-002 | \(P\subseteq NP\) and 3SAT NP-completeness | Known |
| PVNP-O-003 | \(P=NP\iff 3SAT\in P\) | Known/routine consequence |
| PVNP-O-004 | Construct a correct uniform 3SAT decider | Open |
| PVNP-O-005 | Prove its uniform worst-case polynomial bound | Open |
| PVNP-O-006 | Exclude every deterministic polynomial-time 3SAT decider | Open |
| PVNP-O-007 | Establish an unrestricted superpolynomial circuit lower bound, if that route is used | Open |
| PVNP-O-008 | Audit model restrictions and relevant barriers | Open |
| PVNP-O-009 | Independent statement-fidelity review | Open |
| PVNP-O-010 | Lean formalization of the established theorem | Open |

The graph records dependencies, not a claim that a route is likely to succeed. The positive and negative branches remain live alternatives.

## 4. ResearchOS controls

- All open obligations remain open until supported by reviewable mathematical evidence.
- No automated claim promotion is permitted.
- A bounded SAT experiment can discover a counterexample to a proposed algorithm or support a conjecture; it cannot prove a polynomial-time bound for all input lengths.
- A restricted-model lower bound cannot be relabeled as an unrestricted lower bound.
- Lean formalization begins only after the mathematical statement and proof dependencies are sufficiently precise. Kernel verification does not replace review that the formal statement matches the Clay problem.
- Failed, inconclusive, and interrupted attempts must be retained with provenance.

## 5. Immediate research actions

1. Select one candidate positive or negative route and state its exact intermediate theorem.
2. For that theorem, create a dependency graph with all quantifiers and model assumptions.
3. Search for a known theorem that already proves or blocks the proposed intermediate step; attach primary literature references.
4. Red-team the statement for restricted-model leakage, hidden nonuniformity, average-case substitution, and cutoff-dependent bounds.
5. Only then propose a new lemma or computational experiment.

## 6. Acceptance status

D1 is specified at the level of the standard complexity-theoretic target and its NP-complete anchor. D2 is a first dependency graph with explicit open obligations. Both require expert review and literature verification before any claim can advance. No new theorem, algorithm, lower bound, or solution to P versus NP is claimed.
