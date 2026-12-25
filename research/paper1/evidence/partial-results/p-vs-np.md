# P versus NP partial theorem: Cook–Levin completeness reduces the question to SAT

**Classification:** exact standard reduction; not a proof of either equality or separation.

Let \(\mathrm{SAT}\) be the language of satisfiable Boolean formulas. Cook–Levin establishes that SAT is NP-complete under polynomial-time many-one reductions: SAT is in NP, and for every language \(L\in\mathrm{NP}\) there is a polynomial-time computable map \(f_L\) such that
\[
x\in L\iff f_L(x)\in\mathrm{SAT}.
\]

**Theorem.** \(P=NP\) if and only if \(\mathrm{SAT}\in P\).

**Proof.** If \(P=NP\), then \(\mathrm{SAT}\in NP=P\), since SAT is in NP. Conversely, suppose SAT has a deterministic polynomial-time decider. For any \(L\in NP\), compute \(f_L(x)\) in polynomial time and run the SAT decider on \(f_L(x)\). The reduction equivalence guarantees that the answer is YES exactly when \(x\in L\). The composition is polynomial time, so every \(L\in NP\) belongs to P. Since \(P\subseteq NP\) (a deterministic computation is a verifier that ignores its witness), it follows that \(P=NP\). \(\square\)

**What this establishes.** The uniform Turing-machine question is equivalent to deterministic polynomial-time decidability of SAT.

**What it does not establish.** It gives neither a polynomial-time SAT algorithm nor a superpolynomial lower bound. It does not prove a circuit lower bound, and nonuniform circuit complexity is not substituted for uniform P versus NP. PNP-03 and PNP-04 remain OPEN.

**Dependencies.** Cook–Levin NP-completeness and the elementary inclusion \(P\subseteq NP\). The reduction's polynomial-time and yes/no-preservation properties are essential.
