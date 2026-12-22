# Proof verification readiness gate

`imia.proof_readiness.readiness` evaluates one obligation/candidate pair using the semantic alignment registry, assumption dependency review and reproducible evidence replay. It returns a deterministic list of blockers and a decision of BLOCKED or READY_FOR_INDEPENDENT_REVIEW.

The gate requires an accepted alignment, reviewed assumption dependency closure, no recorded counterexamples, a permitted candidate review status, matching replay and no unresolved obligation dependencies. Unknown identities and invalid registry bindings raise ValueError. Assumptions listed in an alignment are assumption IDs. Empty assumption lists are allowed and do not establish that all mathematical assumptions have been identified.

The gate does not authenticate reviewers, independently validate the truth of assumptions, or establish that a finite check proves the candidate statement. A matching replay establishes reproducibility only; a reviewer must independently assess relevance, scope and correctness. Review assertions are caller supplied. Obligation dependencies remain blocked because this registry does not certify them. No state is promoted and proof validity is NOT_ASSESSED.

Run the standard unit test workflow. This is a readiness assessment, not a solution or proof certificate.
