# Autonomous Evidence Lifecycle & Governance Engine Ω

EvidenceLifecycle stores manifest revisions, assessment history and a revalidation queue in the TemporalRegistry SQLite database. Registration and evaluation use write transactions. A failed assessment marks the node and its descendants stale and pending review. A replacement manifest also invalidates the affected closure. The initial manifest requires review and invalidates descendants.

## Operation
1. Create a registry and register an artifact version.
2. Create EvidenceLifecycle(registry, authorized_reviewers).
3. Register a manifest for the current version; evaluate with an explicit timezone-aware clock.
4. Inspect assessment history and queue. Review the artifact separately using the registry.
5. For stale artifacts, register a new artifact version, supply a newly pinned manifest, and repeat review and evaluation. Descendants require their own new versions and dependency pins.

## Limitations
Expiry is checked only when evaluate is called. This is not a background scheduler, and the existing registry's evaluate/review methods do not enforce the evidence gate. Consumers must explicitly call the lifecycle evaluator and the dependency gate before relying on a result. Queue entries are not automatically resolved. Reviewer identities and evidence are metadata, not authenticated. No external evidence retrieval or scientific certification occurs. The caller supplies the clock and reviewer allowlist. A successful assessment is not scientific validation.

## Tests
PYTHONPATH=src python -m unittest discover -s tests -p 'test_evidence_lifecycle.py'
Tests cover expiry, downstream invalidation, revision replacement, missing evidence and history. CI execution must be verified separately.
