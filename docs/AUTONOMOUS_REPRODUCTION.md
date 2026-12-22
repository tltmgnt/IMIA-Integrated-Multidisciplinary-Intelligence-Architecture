# Autonomous Reproduction & Experimental Verification Ω

Milestone 15 adds a reproducibility ledger and a controlled runner interface.

## Execution contract

A manifest binds an experiment and claim to SHA-256 digests for source code,
dataset, and execution environment. An optional expected output digest enables
exact deterministic comparison. A deployment-provided runner receives a
JSON-safe copy of the manifest and returns a JSON object containing observed
outputs. The engine computes the canonical output digest and records the result.

## Dispositions

- REPRODUCED: observed output digest exactly matches the expected digest.
- FAILED: an output was returned but its digest differs from the expected digest.
- INCONCLUSIVE: the runner failed, returned an invalid result, or no expected
  output digest was provided.

These are computational reproduction dispositions, not scientific truth labels.
Exact digest comparison is appropriate for deterministic outputs. Stochastic or
numerically tolerant experiments need a declared comparison protocol, uncertainty
model, and independently reviewed acceptance criteria; this milestone does not
silently invent tolerances.

## Audit record

Each execution stores its manifest digest, source digests, output digest,
executor identifier, timestamps, disposition, bounded error text, previous
record hash, and record hash. SQLite triggers prevent ordinary UPDATE/DELETE
operations. verify_ledger recomputes the append-only hash chain.

## Security boundary

The engine does not execute commands from manifests and does not run arbitrary
code itself. A deployment supplies the runner callback. Production runners must
execute in a separate sandbox/container/VM with least privilege, network and
filesystem restrictions, resource quotas, immutable dependencies, and captured
logs. The current engine does not prove that the supplied runner actually used
the declared code, dataset, or environment digests; deployment orchestration
must independently attest those facts. The local hash chain is tamper-evident,
not tamper-proof against privileged database replacement or pre-anchor edits.

The ledger is a local SQLite store. Multi-node consensus, remote storage,
public-key signatures, institution federation integration, dataset archival,
and automated scientific protocol validation are not implemented here.

## Validation scope

Tests cover matching/mismatching output, runner errors, missing expected output,
manifest validation, JSON safety, ledger retrieval, append-only behavior, and
hash-chain verification. Test execution and CI must be checked independently.
