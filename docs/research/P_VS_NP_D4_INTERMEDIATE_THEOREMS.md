# P versus NP — D4 Intermediate-Theorem Program

**Artifact:** `IMIA-PVNP-D4-001`  
**Status:** Proposed theorem program; no new theorem is asserted  
**Claim state:** `PROPOSED`  
**Resolution:** Both P = NP and P != NP remain open.

## 1. Purpose

D4 converts the D3 route portfolio into explicit intermediate theorem targets. It does not claim that these targets are true, novel, or currently attainable. Every target has fixed objects, quantifiers, model, implication direction, and a fail condition. The positive algorithmic and negative circuit-lower-bound tracks proceed in parallel.

The reference problem is the standard language 3SAT under a fixed polynomially balanced binary encoding. Let n denote encoded input length. A malformed encoding is rejected by the decider.

## 2. Track A — uniform algorithmic branch

### A0. End-to-end target (equivalent anchor)

Find a deterministic Turing machine M and constants c > 0 and k >= 1 such that for every binary string x, M halts within c(n+1)^k steps and accepts exactly when x encodes a satisfiable 3CNF formula.

This is a direct 3SAT-in-P target, hence by NP-completeness implies P = NP. It is the target, not an intermediate result.

### A1. Runtime-composition lemma (routine, formalizable)

For a fixed finite composition of deterministic algorithms whose individual worst-case running times are bounded by polynomials in their input lengths, and whose intermediate output lengths are polynomially bounded, the composed algorithm has a polynomial worst-case running-time bound.

**Quantifiers:** for each fixed composition and its fixed polynomial bounds, there exist constants C,d such that every input x of length n is processed in at most C(n+1)^d steps.

**Role:** closes bookkeeping gaps only. It does not supply a polynomial-time 3SAT algorithm. Any claimed use must enumerate all subroutines, intermediate lengths, and arithmetic costs.

### A2. Uniform structural coverage lemma (open candidate)

For a proposed structural solver S, specify a computable parameter map k(x), a certified decomposition D(x), and a solver bound
T_S(x) <= f(k(x)) (n+1)^c, where f and c are fixed and independent of x.

The candidate bridge is a theorem establishing a uniform polynomial upper bound on the *entire* solver for every 3CNF input, not merely for inputs with k(x) <= K:
there exist constants C,d such that for all x, T_S(x) <= C(n+1)^d.

A sufficient but not necessary route would prove f(k(x)) <= C'(n+1)^e for all x, with fixed C',e. Another route may replace the parameterized solver with a different mechanism on large-parameter instances, provided the combined algorithm and branch-selection costs satisfy one global polynomial bound.

**Open issue:** no such universal parameter domination or fallback algorithm is supplied here. It must not be inferred from bounded benchmarks, typical-case behavior, or a parameter cap.

### A3. Correctness and totality obligations (open for any proposed S)

Prove, for every input x, that S halts, rejects malformed encodings, and accepts iff the encoded formula is satisfiable. Prove the runtime bound separately. A correctness proof without a global runtime bound does not establish membership in P; a runtime bound without correctness does not decide 3SAT.

## 3. Track B — circuit lower-bound branch

Fix a standard Boolean circuit model with fan-in-two AND/OR gates and NOT gates, and let C_n be a circuit on n input bits computing the characteristic function of the fixed 3SAT encoding (malformed strings map to 0). Let size(C_n) count gates. The precise encoding and circuit convention are frozen before any lower-bound claim.

### B1. Polynomial-time-to-circuit implication (routine theorem)

If 3SAT is decidable by a deterministic Turing machine in time n^k for some fixed k, then there is a polynomial-size circuit family {C_n} computing its characteristic function, with size(C_n) <= n^{O(k)} under the fixed encoding/model.

This is the only implication direction needed for the negative route: a sufficiently strong unrestricted circuit lower bound excludes P. The converse is not asserted: arbitrary polynomial-size circuit families may be nonuniform and yield P/poly rather than P.

### B2. Explicit unrestricted lower-bound target (open)

Prove that for every integer k >= 1 and every constant c > 0, there exists n_0 such that for every n >= n_0 and every circuit C on n input bits computing the 3SAT characteristic function:
size(C) > c(n+1)^k.

This eventual, all-length formulation is a sufficient target to exclude polynomial-size circuit families, and therefore excludes P. It is stronger than merely showing a lower bound on a subsequence. A direct deterministic time lower bound for 3SAT would also suffice and need not pass through circuits.

### B3. Model-transfer obligation (open for restricted results)

If a proof first establishes a lower bound for a restricted class R_n, it must prove a transfer theorem whose conclusion is B2 for the unrestricted circuit model. State the simulation direction, size blow-up, depth/fanin/basis assumptions, and quantifiers. A lower bound for R_n alone is not such a transfer: proving that small R_n circuits are impossible says nothing about unrestricted circuits unless the target circuits can be transformed into R_n with controlled overhead.

## 4. Cross-track comparison and non-implications

| Result | What it would establish | What it would not establish by itself |
|---|---|---|
| Polynomial algorithm on bounded-treewidth 3CNF | A restricted algorithmic result | 3SAT in P |
| FPT bound f(k)n^c | FPT in parameter k | Polynomial time when k is unbounded |
| A1 runtime composition | Correct polynomial bookkeeping for a fixed pipeline | Existence/correctness of a 3SAT solver |
| B2 unrestricted circuit lower bound | 3SAT not in P/poly, hence P != NP | No stronger claim about unrelated functions |
| Lower bound for one restricted circuit class | Separation from that class | B2, absent a valid transfer |
| Polynomial-size nonuniform circuits | 3SAT in P/poly | 3SAT in P |

## 5. ResearchOS evidence contract

For every attempted theorem, store: exact statement and version; definitions/encoding; proof dependencies; cited prior results; assumptions/axioms; quantifier audit; model audit; counterexamples and failed attempts; independent reviewer; and claim-state decision.

Required adversarial checks:
- Search for hidden dependence on k, n, a cutoff, advice, or input distribution.
- Check whether the proof establishes all n or only infinitely many n.
- Verify that a circuit simulation has the correct direction and size overhead.
- Separate uniform algorithms from nonuniform circuit families.
- Check malformed encodings and representation-size overhead.
- Try to falsify every claimed implication before formalization.

A1 may be formalized after statement review. A2 and A3 remain open until an actual algorithm and proof are supplied. B1 may be formalized after fixing the machine/circuit simulation conventions. B2 and B3 remain open. Lean proof checking is downstream of statement-fidelity review; Rust tests can validate tooling and artifacts but cannot prove these mathematical claims.

## 6. Acceptance status

D4 is a theorem-target program, not a proof. It contributes no new algorithm, lower bound, or resolution of P versus NP. The two direct branches remain active and independently falsifiable.
