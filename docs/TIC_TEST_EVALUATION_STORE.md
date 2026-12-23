# TIC transactional held-out evaluation store

This increment upgrades duplicate-split detection from an offline snapshot
check to an atomic SQLite registry. The database has unique constraints on
both `split_id` and `ledger_id`, append-only update/delete triggers for both registry metadata and entries, a
monotonic sequence, a signed entry per registration, and a hash chain. The
registry ID is included in every signed entry, so editing the metadata cannot
relabel a valid history as a different registry.
Registration uses `BEGIN IMMEDIATE` so concurrent writers against the same
database serialize before checking the tail and inserting.

## Register

Install optional dependencies and generate/provision an Ed25519 registry
private key outside the repository. The ledger uses separate custodian and evaluator public keys; the registry signing key is separate from both.

```sh
pip install -e ".[annotation-test]"
python scripts/tic_test_evaluation_store.py register \
  --database /secure/tic-evaluations.sqlite \
  --ledger path/to/ledger.json \
  --ledger-custodian-public-key path/to/custodian-trusted-public.pem \\
  --ledger-evaluator-public-key path/to/evaluator-trusted-public.pem \
  --split-manifest path/to/frozen-split.json \
  --test-inventory path/to/test-inventory.jsonl \
  --candidate path/to/locked-candidate.bin \
  --report-artifact path/to/final-report.json \
  --registry-private-key /secure/registry-private.pem \
  --signer-id custodian-01
```

The command first verifies the complete signed evaluation ledger and all
bound artifacts, then atomically inserts the registration. A second
registration for the same split or ledger fails at the database uniqueness
constraint. The signed entry binds the registry ID, sequence, split, ledger digest, signer,
timestamp, and previous-entry digest. Metadata update/delete triggers provide
a guardrail against accidental edits; signature verification remains the
security boundary if an administrator removes those triggers. The signed
entry is then verifiable:

```sh
python scripts/tic_test_evaluation_store.py verify \
  --database /secure/tic-evaluations.sqlite \
  --trusted-public-key /secure/registry-trusted-public.pem
```

## Operational boundary

Atomic uniqueness applies only to clients using this same authoritative
SQLite database. Deploy on a supported local filesystem with tightly
controlled write permissions, protected backups, and one authoritative
database file. Do not use copied database files or independent replicas as
authoritative registries. For multi-host deployments, migrate the same schema
and transaction contract to a central transactional database with a unique
constraint on frozen split ID and authenticated service endpoints.

SQLite triggers and signatures do not stop an administrator from replacing the
database file, dropping triggers, restoring an old backup, or copying the
test set. Enforce actual data access through separate object-store/service ACLs,
custodian/evaluator role separation, immutable external audit logs, and backup
retention controls. Independently test those controls before claiming that
test-set access itself is one-time. Private signing keys remain external.
