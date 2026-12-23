# TIC held-out test access and one-time evaluation protocol

## Purpose and trust boundary

The held-out test set is reserved for one final evaluation after candidate
selection is complete. Training data may be used for fitting; validation data
may be used for selection; test data is not a tuning resource.

The signed ledger records exactly two events for one frozen split:
1. **Access authorization**: a trusted signer records the evaluator, purpose,
   UTC authorization time, candidate artifact SHA-256, protocol version, and
   preregistered metric identifiers. The signed event must also include the
   enclosing `ledger_id` and frozen `split_id`; both are checked against the
   ledger envelope and the release token.
2. **Evaluation completion**: the evaluator records the same candidate,
   protocol, and identity; the exact metric identifiers and values; evaluation
   time; and SHA-256 of the report artifact.

The authorization event is signed by the custodian key; completion is signed
by a distinct evaluator key. The validator requires two different externally
trusted Ed25519 public keys and different custodian/evaluator identities. The
events are linked by SHA-256. The ledger binds the split manifest and exact test
inventory bytes. Verification requires a trusted public key provisioned
out-of-band. Never commit private keys.

## Prepare and verify

1. Freeze the candidate artifact, split manifest, and test-only inventory.
   The test inventory JSONL contains one `{"item_id":"..."}` object per line
   and must match exactly the test assignments in the split manifest.
2. Before test access, preregister a protocol version and a unique, complete
   list of metric IDs. Compute candidate, split, and inventory SHA-256 digests.
3. Create and sign the `access_authorized` event with sequence 1 and a null
   previous-event digest. Include `ledger_id` and `split_id` exactly as they
   appear in the outer ledger and frozen split manifest. Record a timezone-aware
   UTC timestamp. Sign canonical JSON with the custodian Ed25519 key.
4. After the one permitted evaluation, create and sign the
   `evaluation_completed` event with sequence 2. Its previous-event and
   authorization-event digests must equal the SHA-256 of the complete signed
   authorization event. Use the same evaluator, candidate digest, and protocol.
   Report every preregistered metric exactly once; do not add metrics after
   observing test results. Sign the completion event with the evaluator private key.
5. Validate the complete ledger:

```sh
pip install -e ".[annotation-test]"
python scripts/tic_test_evaluation.py \
  --ledger path/to/test-evaluation-ledger.json \
  --trusted-custodian-public-key path/to/custodian-ed25519-public.pem \
  --trusted-evaluator-public-key path/to/evaluator-ed25519-public.pem \
  --split-manifest path/to/frozen-split.json \
  --test-inventory path/to/test-inventory.jsonl \
  --candidate path/to/locked-candidate.bin \
  --report-artifact path/to/final-evaluation-report.json \
  --output path/to/ledger-verification.json
```

The verifier rejects a second event, extra event, invalid signature, broken
hash chain, evaluator/candidate/protocol drift, changed artifacts, inventory
mismatch, metric-set changes, non-finite metrics, and evaluation timestamps
that do not follow authorization.

## Operational controls still required

This is a signed audit record, not an access-control mechanism. It cannot
prevent copying, unrecorded reads, multiple evaluations outside the ledger,
or a privileged operator from retaining test data. Enforce actual access
through a separate restricted data service or object-store ACL, separate
custodian/evaluator roles, immutable access logs, and a release process that
does not expose raw test items to model developers. Store signed ledgers and
reports in append-only or write-once storage. A verifier run cannot prove that
no unrecorded access occurred.

Metric values are recorded, not recomputed. A valid signature proves integrity
relative to the externally trusted key, not scientific correctness,
representativeness, statistical power, or candidate quality. A single final
test result does not replace replication or independent validation.


## Cross-ledger uniqueness registry

The per-split ledger alone cannot detect a second independently created ledger for the same split. Use the signed registry documented in `docs/TIC_TEST_EVALUATION_REGISTRY.md` to detect duplicate split registrations in a supplied registry history. The offline verifier is not an atomic global lock: production enforcement still requires a single-writer transactional service, a unique database constraint on split ID, immutable storage, and access-control permissions.
