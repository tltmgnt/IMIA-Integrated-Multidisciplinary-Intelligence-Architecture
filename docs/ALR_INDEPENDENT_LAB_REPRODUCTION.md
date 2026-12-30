# ALR-06 — Independent laboratory reproduction assessment

This module compares two supplied laboratory run manifests. It does **not** itself establish independent reproduction. Matching declared output digests produce `RECORDED_UNVERIFIED`; mismatching declarations produce `NOT_REPRODUCED`.

Both runs must:
- bind the same required input SHA-256 and full source commit SHA;
- declare successful completion;
- provide valid command, toolchain, environment, input, and output digests;
- use distinct run IDs, operator IDs, implementation IDs, and environment digests;
- declare the same command and toolchain digests.

## Evidence and governance boundaries

The assessor does not retrieve or rehash raw artifacts, authenticate operator identity, attest implementation or environment isolation, or prove that the supplied locators resolve to the declared bytes. The independence fields are manifest assertions, not authenticated facts.

Every assessment explicitly records:
- raw artifact retrieval and rehash: NOT PERFORMED;
- identity authentication and environment attestation: NOT ESTABLISHED;
- CampaignEvidenceRegistry validation: NOT PERFORMED;
- scientific truth: NOT ESTABLISHED;
- claim transition: NONE;
- evidence promotion: NOT_AUTHORIZED;
- TECT-X governance: REVIEW_REQUIRED.

The repository's `CampaignEvidenceRegistry` remains the authoritative campaign/reproduction validator. A manifest comparison must not bypass its implementation/operator/environment, output, evidence, and input-provenance checks. TECT-X remains the authority for claim-state transitions. This assessor neither registers evidence nor promotes claims.

## Eventuality contract

See [ALR-06 eventuality matrix](ALR_06_EVENTUALITY_MATRIX.md) and the machine-readable catalog at `schemas/alr_06_eventuality_catalog.json`. Catalog entries include malformed manifests, digest/source mismatch, incomplete runs, duplicate IDs, independence conflicts, method disagreement, output mismatch, unverified matching declarations, missing artifacts, spoofed identity/environment, registry/governance failure, persistence/recovery, and unknown events.

## Tests and execution

Run:

```bash
python -m pytest -q tests/test_alr_independent_reproduction.py tests/test_alr_06_eventuality_catalog.py
```

Exact-head CI and an independent clean-checkout reproduction are required. Authored tests are not verification evidence until executed successfully against the exact PR head.
