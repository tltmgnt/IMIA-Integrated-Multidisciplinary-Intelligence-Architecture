# P versus NP — SAT Structural Literature Register

**Review date:** 2026-12-26  
**Status:** preliminary targeted review; verify primary texts and exact theorem statements before publication.

## SAT structural parameters and algorithms

### 1. Samer and Szeider — incidence treewidth for #SAT (2006)

Marko Samer and Stefan Szeider, “A Fixed-Parameter Algorithm for #SAT with Parameter Incidence Treewidth,” arXiv:cs/0610174 (2006).

- Defines incidence treewidth using the bipartite variable-clause graph.
- Gives an FPT algorithm for #SAT parameterized by incidence treewidth.
- Relevance: establishes incidence graph width as a known parameter; not a new contribution for this project.
- Source: https://arxiv.org/abs/cs/0610174

### 2. Samer and Szeider — constraint satisfaction with bounded treewidth (2010)

Marko Samer and Stefan Szeider, “Constraint satisfaction with bounded treewidth revisited,” Journal of Computer and System Sciences 76(2), 103–114 (2010). DOI: 10.1016/j.jcss.2009.04.003.

- Classifies combinations of primal, dual, and incidence treewidth with other CSP parameters.
- Discusses the distinction between CSP and SAT parameterized by incidence treewidth.
- Relevance: warns against transferring tractability/hardness results between CSP and SAT without checking assumptions.
- Source: https://www.sciencedirect.com/science/article/pii/S0022000009000300

### 3. Slivovsky and Szeider — faster #SAT for incidence treewidth (SAT 2020)

Friedrich Slivovsky and Stefan Szeider, “A Faster Algorithm for Propositional Model Counting Parameterized by Incidence Treewidth,” SAT 2020, LNCS 12178, 267–276. DOI: 10.1007/978-3-030-51825-7_19.

- Improves the exponential factor in the incidence-treewidth #SAT algorithm from 4^k to 2^k using zeta transforms and covering products.
- The paper states an asymptotic optimality result subject to SETH.
- Relevance: any new incidence-width approach must compare against this established algorithmic baseline.
- Sources: https://doi.org/10.1007/978-3-030-51825-7_19 ; https://pmc.ncbi.nlm.nih.gov/articles/PMC7326555/

### 4. Ganian and Szeider — new width parameters for SAT and #SAT (2021)

Robert Ganian and Stefan Szeider, “New width parameters for SAT and #SAT,” Artificial Intelligence 295 (2021), 103460. DOI: 10.1016/j.artint.2021.103460.

- Studies consensus and conflict graph treewidth.
- Introduces h-modularity, inspired by community structure.
- Gives FPT algorithms for relevant SAT/#SAT parameterizations and hardness results for other combinations.
- Relevance: a new “community topology” or clause-interaction measure must be compared to these known parameters.
- Source: https://www.sciencedirect.com/science/article/pii/S0004370221000114

### 5. SAT 2026 — canonical generalization of OBDD

“A Canonical Generalization of OBDD,” LIPIcs SAT 2026.

- Presents a representation/width-based algorithmic framework and discusses bounded primal/incidence treewidth tractability.
- Relevance: current structured-representation research is active; compare any proposed representation width against factor-width and OBDD-related measures.
- Source: https://drops.dagstuhl.de/storage/00lipics/lipics-vol377-sat2026/html/LIPIcs.SAT.2026.10/LIPIcs.SAT.2026.10.html

## P versus NP lower-bound barriers

### 6. Razborov and Rudich — natural proofs (1997)

Alexander A. Razborov and Steven Rudich, “Natural Proofs,” Journal of Computer and System Sciences 55(1), 24–35 (1997).

- Establishes a conditional barrier for broad classes of constructive, large properties useful for circuit lower bounds, assuming strong pseudorandom generators.
- Relevance: a proposed combinatorial invariant intended to prove strong circuit lower bounds must analyze whether it falls within the natural-proofs framework.
- Primary publication details should be verified before final bibliography.

### 7. Aaronson and Wigderson — algebrization (2009)

Scott Aaronson and Avi Wigderson, “Algebrization: A New Barrier in Complexity Theory,” ACM Transactions on Computation Theory 1(1), Article 2 (2009). DOI: 10.1145/1490270.1490272.

- Identifies algebrization as a barrier beyond relativization for many major complexity questions, including P versus NP.
- Relevance: a lower-bound strategy should state why it is not defeated by known barrier frameworks.
- Source: https://doi.org/10.1145/1490270.1490272

## Reading and verification policy

For every item:
1. Obtain the primary paper or publisher version.
2. Verify theorem numbering, hypotheses, parameter definitions, and runtime.
3. Record whether the decomposition is part of the input or must be computed.
4. Record exact input encoding and whether formulas are CNF, bounded clause width, or another representation.
5. Distinguish SAT from #SAT and CSP.
6. Record the parameterized assumption (e.g., FPT versus W[1], SETH) separately from P versus NP.
7. Do not describe an FPT result for a restricted parameter as a polynomial-time algorithm for unrestricted SAT.
