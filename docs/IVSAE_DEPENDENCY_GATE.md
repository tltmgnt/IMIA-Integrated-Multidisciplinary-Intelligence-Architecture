# IVSAE-Ω milestone 2: dependency gate

This prototype connects the bounded IMIA workflow to a local dependency snapshot. Each node holds a run artifact, a review flag and a map of dependency IDs to SHA-256 digests of complete artifacts (computed by integration_acceptance.digest). assess traverses the target's dependency closure, checking artifact integrity, PASS verification, approval flags, missing nodes, cycles and pinned versions. A changed upstream artifact blocks downstream eligibility until references are updated and reviewed.

run_and_assess executes the existing workflow and creates a pending-review node. A pending node cannot pass the gate. The output is eligibility for human review, not scientific validation.

Run:
```bash
pip install -e '.[dev]'
python -m unittest discover -s tests -p 'test_dependency_gate.py' -v
```

## Limits
This is a local snapshot prototype. Review flags are caller-supplied, not authenticated or bound to an approval record. There is no persistent temporal registry, automatic event propagation, independent reproduction, six-campaign orchestration, or full TKI/TECT/ISVEE integration. The audit check verifies internal consistency, not authenticity or truth. Re-evaluation must be explicitly invoked after changes. Tests use synthetic fixtures; run CI before merging. The branch is stacked on the IVSAE acceptance-check branch.
