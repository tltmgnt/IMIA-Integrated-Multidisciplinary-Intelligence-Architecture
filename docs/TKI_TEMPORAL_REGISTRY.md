# TKI-Ω temporal registry prototype

This local SQLite registry connects the bounded IMIA workflow to the IVSAE dependency gate. Register an internally consistent run artifact with put(node, artifact, dependencies), where dependencies maps upstream node IDs to digests from integration_acceptance.digest. Review with review(node, True) only after upstream nodes are eligible. Evaluate with evaluate(node). Close with close().

Each put stores a new version, resets review, and marks all downstream heads stale and pending in the same transaction. Revoking review also invalidates descendants. Revalidation requires new downstream versions with current pins and explicit review. The events() method exposes local version, review and invalidation events. snapshot() returns current heads; old versions are retained in the versions table.

## Test
```bash
pip install -e '.[dev]'
python -m unittest discover -s tests -p 'test_temporal_registry.py' -v
```

Tests cover persistence, transitive invalidation, repair, revocation, cycles, invalid pins, pending reviews and unknown nodes. Tests are synthetic; run CI before merging.

## Limits
Local SQLite storage is not authenticated, signed, distributed, or tamper-proof. Review is a caller-supplied boolean, not verified identity. No background worker or external event ingestion is provided. The registry does not independently reproduce scientific claims or execute the six research campaigns. Artifact integrity is internal consistency, not scientific truth. The branch is stacked on PR #240 and PR #239.
