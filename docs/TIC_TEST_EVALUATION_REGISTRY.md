# TIC held-out evaluation registry

The signed per-split evaluation ledger records one authorization and one final
evaluation. This registry adds a signed sequence of registrations so duplicate
registrations for the same split can be detected in the supplied history.
Each entry binds the split ID, ledger ID, exact ledger-file SHA-256, signer,
UTC timestamp, sequence number, and previous entry digest.

Use a custodian-controlled Ed25519 key and provision the trusted public key
out-of-band. Keep the private key outside the repository. Store each ledger as
a file named ledger-id.json in the ledger directory. Entries start at sequence
1; the first previous-entry digest is null; each later entry references the
SHA-256 digest of the preceding complete signed entry.

Verify the snapshot:

    pip install -e ".[annotation-test]"
    python scripts/tic_test_evaluation_registry.py --registry path/to/registry.json --trusted-public-key path/to/trusted.pem --ledger-directory path/to/ledgers --output path/to/verification.json

The verifier checks signatures, contiguous sequence, hash chaining, unique
split and ledger IDs, exact ledger digests, and identity agreement.

## Deployment boundary

This is an offline verifier for a supplied registry snapshot. It cannot prove
that another fork or omitted history does not exist. It does not implement
atomic compare-and-append, global uniqueness, concurrent writer exclusion,
or test-set access permissions. Those require a centralized transactional
service, a unique database constraint on frozen split ID, authenticated
custodian authorization, immutable append-only storage, and restricted
object-store permissions. Do not claim one-time access enforcement until
those controls are deployed and independently tested.

A valid signature authenticates bytes relative to the externally trusted key;
it does not validate metric correctness, scientific truth, or candidate quality.


For atomic uniqueness among writers, use the transactional SQLite implementation in `docs/TIC_TEST_EVALUATION_STORE.md`. The offline signed snapshot validator remains useful for portability and audit review but is not a concurrency-control mechanism.
