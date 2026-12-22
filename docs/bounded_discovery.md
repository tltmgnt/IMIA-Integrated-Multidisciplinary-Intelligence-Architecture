# Bounded discovery experiment

Run `python -m imia.discovery_workflow` and `pytest tests/test_discovery_workflow.py`.
The example searches for an integer polynomial equal to a supplied polynomial
in Z[x], represented by coefficients in ascending degree order. The search is
finite and capped at 100,000 candidates. Sample screening can miss errors;
exact coefficient comparison establishes equality only in Z[x].

## Six workstreams

1. Review history: SQLite records persist by handoff digest. The API revalidates
   review fields and rejects stale bindings. It is not a tamper-proof store,
   and latest decision is not a proof-validity state.
2. Candidate generation: enumerate a bounded coefficient box.
3. Strategy comparison: compare sample screening and exact coefficient checking.
4. Repair: calculate a coefficient correction and recheck it. This is not
   general proof repair.
5. Workflow: generate, screen, rank, verify and produce a digest-bound report.
   Replay recomputes the report; it does not merely check the digest.
6. Benchmark: small deterministic examples with counterexamples and exact checks.

## Limits

This is a narrow executable prototype, not a general conjecture generator,
formal proof assistant, independent human review service, or solution to any
Millennium Prize Problem. No automatic proof status advancement is authorized.
Reviewer identities are asserted, not authenticated. The review registry and
polynomial workflow are separate components; no proof is promoted by the
workflow. Further work must connect actual formal proof artifacts and independent
verification to the review protocol, and test on nontrivial mathematical tasks.
