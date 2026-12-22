# Discovery review bridge

Run a bounded experiment with `imia.discovery_workflow.run`, then use
`imia.discovery_review.handoff` to create a digest-bound review package.
Use `imia.proof_review.record_review` to construct an asserted reviewer decision
and `imia.discovery_review.record` to persist it in a
`imia.bounded_discovery.ReviewRegistry`. Query `status` for the current artifact.

The bridge replays the report before handoff, rejects stale review bindings,
and blocks acceptance of unresolved discovery reports through its record API.
Changed inputs or results produce a different handoff fingerprint. Direct
access to the underlying registry bypasses the bridge's unresolved check.

Acceptance is not proof certification. Reviewer identity is not authenticated,
and the registry is not tamper-proof. This workflow is restricted to integer
polynomial identities, not Millennium Prize Problem solutions.

Run `pytest tests/test_discovery_review.py` for the integration tests.
