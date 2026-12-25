# W26.11 — Frozen benchmark release provenance and integrity

**Implementation status:** Implemented in this increment; CI validation pending.  
**Validation status:** Not yet independently evaluated.  
**Purpose:** Bind the exact bytes used by an active-learning or sequential-policy benchmark to a versioned release manifest.

## Required release artifacts

A release manifest requires one artifact for each role:

- train data;
- validation data;
- held-out test data;
- split manifest;
- source register;
- preregistered protocol;
- candidate implementation/configuration;
- baseline bundle;
- analysis plan;
- environment lock.

Every artifact records a stable ID, role, version, source reference, license identifier, byte count and SHA-256 digest. The manifest itself receives a canonical JSON SHA-256 digest. Verification requires the exact artifact bytes and rejects missing, extra, or modified inputs.

## API

```python
from imia.w26_11_benchmark_release import (
    build_benchmark_release_manifest,
    verify_benchmark_release_manifest,
)

manifest = build_benchmark_release_manifest(
    release_id="active-learning-eval-001",
    version="1.0.0",
    created_utc="2026-12-25T12:00:00Z",
    artifacts=artifact_records,  # each record includes content: bytes
)
report = verify_benchmark_release_manifest(manifest, artifact_bytes_by_id)
```

The artifact contents are hashed, not copied into the manifest. Keep sensitive or licensed source data in controlled storage and distribute only the manifest and permitted artifacts.

## Relationship to existing controls

W26.11 complements rather than replaces the TIC dataset split validator, signed source-batch custody register, preregistered experiment protocol, and one-time held-out test evaluation ledger. The source register's signature and split semantics must still be verified by their dedicated validators. This manifest provides a common byte-level release envelope for the W26.8/W26.9 evaluation artifacts and the W26.10 policy/baseline artifacts.

## Explicit limitations

- A digest proves byte identity relative to the supplied bytes; it does not prove who created them or whether they are authentic.
- A source reference and license identifier are caller-supplied metadata.
- The manifest does not verify the source-register signature, dataset split assignments, semantic duplicates, leakage groups, representativeness, or test-set access controls.
- Separate train/validation/test artifact digests do not prove that their records are disjoint. Use the split validator and an independently reviewed leakage policy.
- A preregistration artifact digest does not prove the protocol was registered before outcomes were known. Use trusted timestamps/custody and the existing signed custody workflow.
- The manifest does not establish that a dataset is independently curated, that baselines are fair, or that the candidate is scientifically superior.

## Acceptance gates

1. Unit tests reject incomplete role sets, duplicate IDs/roles, malformed timestamps, non-byte content, missing/extra artifacts, and digest drift.
2. CI passes on the exact PR head.
3. A real benchmark release is assembled from independently sourced data, with its signed source register, split manifest, preregistration and candidate/baseline artifacts.
4. An independent reviewer verifies the release from retained bytes and reproduces the declared evaluation.
5. Held-out results, sample sizes, domain strata, baseline comparisons and uncertainty are reported without converting software-integrity checks into scientific-validity claims.

**Next action:** assemble and independently review the first real W26.11 release package; do not populate it with synthetic data represented as independent observations.
