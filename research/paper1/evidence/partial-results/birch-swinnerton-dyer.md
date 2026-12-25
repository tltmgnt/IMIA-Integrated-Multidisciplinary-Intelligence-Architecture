# BSD partial theorem: the rank-zero and rank-one cases

**Classification:** established special-case theorem under the standard modularity and Gross–Zagier–Kolyvagin framework; not the all-ranks BSD conjecture.

Let \(E/\mathbb Q\) be an elliptic curve and \(L(E,s)\) its Hasse–Weil \(L\)-function with the standard analytic continuation. The modularity theorem gives the modular form attached to \(E\) and the analytic continuation/functional equation of \(L(E,s)\). The Gross–Zagier formula relates the first derivative in the analytic-rank-one setting to the Néron–Tate height of a Heegner point; Kolyvagin's Euler-system arguments control the Mordell–Weil group and Tate–Shafarevich group in analytic rank zero and one.

**Special-case theorem (rank 0 or 1).** In the standard hypotheses and normalizations of the Gross–Zagier–Kolyvagin results:
- if \(\operatorname{ord}_{s=1}L(E,s)=0\), then \(E(\mathbb Q)\) has rank \(0\);
- if \(\operatorname{ord}_{s=1}L(E,s)=1\), then \(E(\mathbb Q)\) has rank \(1\).

The theorem gives the rank equality in the stated analytic-rank-zero and analytic-rank-one cases. The converse direction from algebraic rank alone is not asserted here. These are special-case results, not an argument for arbitrary analytic or algebraic rank.

**Dependency ledger.** This statement imports modularity, the Gross–Zagier formula, and Kolyvagin's Euler-system theorem, including their precise hypotheses and local conditions. This note is a theorem-map, not a rederivation of those deep results. Before using it in a formal proof, each cited theorem must be instantiated with the exact curve, conductor, Heegner hypotheses (where applicable), local factors, and \(L\)-function normalization.

**What this establishes.** BSD rank equality is known in analytic rank zero and one under the cited theorem framework.

**What it does not establish.** It does not prove rank equality for arbitrary rank, nor the refined leading-coefficient formula in full generality. BSD-01 and BSD-03 remain OPEN for arbitrary rank; BSD-04 remains separate.

**Normalization warning.** The Clay/Wiles statement's incomplete \(L\)-series omits specified Euler factors. Any transfer from a completed or differently normalized \(L\)-function must explicitly show that the removed local factors are nonzero at \(s=1\) and do not change the order of vanishing.
