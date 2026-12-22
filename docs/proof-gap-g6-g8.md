# G6–G8 proof-gap analysis

Run `python -m imia.proof_gap_g6_g8` in the installed project for a JSON report on an illustrative unresolved bridge.

- G6: general proof construction.
- G7: justification over the full required domain.
- G8: translation between theories, including preservation of the required property.

Construct Obligation records and call analyze(). Each record declares its statement, domain, prerequisites, evidence references, review status, and (for G8) source and target theories. The report computes transitive blockers, missing dependencies and cycles. Review closure requires reviewed evidence for every reachable obligation and a specified domain; G8 also requires both theory labels.

The example is not a mathematical proof. A review label or evidence reference is not a checked proof, and finite tests do not establish a universal statement. The analyzer does not authenticate evidence, discover missing obligations, construct proofs, check translations, or integrate with the transactional discharge registry. It always reports theorem_established=false. Formal proof construction, independently checked generalization and translation, and registry integration remain necessary.
