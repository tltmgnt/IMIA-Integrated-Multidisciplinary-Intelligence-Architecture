# IMIA Milestone 25 — Research Portfolio Prioritization & Optimization Ω

## Purpose
Create a transparent, evidence-aware decision-support engine for ranking research projects and allocating a declared budget across a dependency-constrained portfolio.

## Scoring
Each project receives six caller-supplied normalized dimensions: novelty, impact, expected information gain, feasibility, evidence gap, and urgency. A preregistered weight vector must sum to one. Weighted benefit is multiplied by one minus declared risk; the result is divided by declared cost for a utility-per-cost heuristic.

## Allocation
The deterministic greedy allocator considers dependency-closed project packages, checks budget and optional per-domain caps, and repeatedly selects the feasible package with the highest marginal risk-adjusted utility per cost. Prerequisites are selected before dependents.

## Auditability
The report includes normalized inputs, weights, policy digest, candidate rankings, selected projects, domain allocation, unallocated budget, rejection reasons, and epistemic limitations. Reports are stored in an append-only SQLite table with a SHA-256 hash chain.

## Limitations
This is a heuristic, not a globally optimal mixed-integer solver. Scores, risks, costs, and dependencies are user-supplied and not independently validated. The weighted score encodes policy preferences, not objective scientific value. It does not estimate real-world return on investment, verify grant eligibility, commit funds, or launch projects.

## Governance
Every recommendation is marked for human review and resource authorization. The engine does not alter scientific claims or determine truth. Hash chaining is tamper-evident, not tamper-proof.
