# Obligation check selection

The selector accepts validated obligations, candidate reviews, a mapping of obligation IDs to explicit Requirement(check, candidate_statement) records, and a pool of manifests.

For each obligation it matches the problem ID, exact candidate statement and check identifier. Exactly one matching manifest is selected. Missing requirements, no matches and multiple matches produce NO_REQUIREMENT, NO_MATCH and AMBIGUOUS decisions respectively. The selection list records only non-selected decisions; selected checks appear in the orchestration results.

Unknown IDs, duplicate candidate IDs and unsupported check identifiers fail validation. Selected manifests are validated by the existing evidence executor. Invalid selected manifests raise an error rather than silently falling back.

The selector does not establish that a candidate statement implies an obligation. That relationship requires independent review. Replayed evidence is not mathematical proof; no obligation or candidate status is promoted. Dependencies remain unresolved.

Run the unit tests with the repository's standard test workflow. This is bounded orchestration, not autonomous theorem proving.
