# D11-R02 — Independent quantifier-normalization derivation

**Artifact:** IMIA-PVNP-D11-R02-001  
**Status:** formalized; independent statement review pending  
**Evidence class:** independent derivation (formal Lean artifact)  
**Claim state:** PROPOSED  
**Solution claim:** false

## Frozen statement

Fix one size function s : ℕ → ℕ, representing the minimum size of a circuit in one fixed circuit model for the length-n slice of one fixed language and encoding.

Canonical form:

∀ k ∈ ℕ, k ≥ 1: ∃ N_k ∀ n ≥ N_k: n^k < s(n).

Constant-strengthened form:

∀ k ∈ ℕ, k ≥ 1, ∀ c ∈ ℝ, c > 0: ∃ N_{k,c} ∀ n ≥ N_{k,c}: c(n+1)^k < s(n).

The circuit model, language, encoding, length indexing, and size measure are held fixed across both statements. The equivalence is about the quantifier/threshold formulations only.

## Independent derivation

### Strengthened implies canonical

Fix k ≥ 1. Instantiate the strengthened statement with c=1. For all sufficiently large n, (n+1)^k < s(n). Since n^k ≤ (n+1)^k for natural n, it follows that n^k < s(n). The same threshold suffices.

### Canonical implies strengthened

Fix k ≥ 1 and a real c > 0. Apply the canonical statement at exponent k+1. It supplies N1 such that n^(k+1) < s(n) for n ≥ N1. By the Archimedean property choose a natural N2 > c·2^k. Set N=max{N1,N2,1}. For n ≥ N, we have n ≥ 1, c·2^k < n, and n+1 ≤ 2n. Therefore

c(n+1)^k ≤ c(2n)^k = c·2^k·n^k < n·n^k = n^(k+1) < s(n).

Thus the strengthened statement holds with an explicit threshold construction. The threshold depends on the fixed k,c and the canonical threshold for exponent k+1, not on a circuit selected at length n.

## Formal artifact

formal/lean/IMIA/PvsNPQuantifierNormalization.lean defines both predicates over an arbitrary fixed size function and proves both implications and their equivalence. The theorem does not assume or prove that the required lower-bound predicate holds for the actual 3SAT circuit-size function.

## Scope and falsification checks

- Same fixed size function, circuit model, language, encoding, and length indexing are required.
- The threshold may depend on k,c; it must not depend on a particular circuit.
- The reverse direction uses exponent k+1, not k.
- The argument proves an eventual bound for every length beyond a threshold, not merely infinitely many lengths.
- It does not transfer restricted-circuit lower bounds to unrestricted circuits.
- It does not prove any lower bound for 3SAT or separate P from NP.

## Reproduction status

The Lean artifact is a separately written formal derivation and is submitted for clean CI compilation. A second-person statement-fidelity review and independent review receipt remain outstanding. Until that review is recorded, D11-R02 is not marked REVIEWED and D12 certification remains blocked.

**Conclusion:** quantifier-form equivalence only; no P=NP or P≠NP result is claimed.
