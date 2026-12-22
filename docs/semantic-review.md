# Semantic correspondence review

SemanticReview records a reviewer, justification, decision, unresolved discrepancies, obligation ID, and both statement structures. ACCEPTED requires no unresolved discrepancies. A changed obligation or either statement structure makes the review STALE. INCONCLUSIVE and REJECTED do not establish correspondence.

Use assess_review to report the review status and literal discrepancies independently. A review is a recorded judgment, not an automated equivalence proof. Even ACCEPTED leaves proof validity NOT_ASSESSED. Reviewers must assess definitions, quantifiers, assumptions and intended meaning; literal equality alone is not proof.

Run the unit tests with the repository's standard test setup. This module does not authenticate reviewers, establish mathematical equivalence, or persist a registry; storage and integration are future work.
