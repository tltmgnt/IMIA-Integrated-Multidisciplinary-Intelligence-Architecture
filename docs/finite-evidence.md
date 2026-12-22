# Persistent finite-check evidence

Pass the report returned by `review_candidate` to
`write_evidence(directory, report)`. The artifact is a JSON record named by
the SHA-256 digest of the canonical JSON report. Read it with
`read_evidence(path)` to verify the digest and filename. The report includes
candidate identity, statement, finite check result and any counterexample.

The digest provides content integrity, not author authentication, predicate
alignment, reproducibility of execution, or mathematical proof. A counterexample
is meaningful only if the predicates correctly encode the candidate. Store the
domain, predicate version and execution environment separately for reproducibility.
The writer is not an atomic concurrent store; use a trusted local directory.
No automatic CI execution or candidate status promotion is performed.
