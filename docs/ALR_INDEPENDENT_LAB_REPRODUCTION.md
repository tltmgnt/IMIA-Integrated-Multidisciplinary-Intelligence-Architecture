# ALR-06 — Independent laboratory reproduction

This increment adds a fail-closed assessment contract for two run records. Both
runs must bind the same exact input digest and source commit, complete successfully,
and provide digests for command, toolchain, environment, and raw output. Run IDs,
operator IDs, and environment digests must be distinct.

Matching output digests produce a REPRODUCED assessment. Different outputs produce
NOT_REPRODUCED. Missing provenance, same operator/environment, or mismatched input
and source commit are rejected rather than silently counted as reproduction.

## Boundaries

- This module assesses supplied run manifests; it does not launch a laboratory
  experiment, authenticate operator identity, attest environment isolation, or
  fetch/rehash artifacts at the supplied locators.
- Distinct operator strings and environment digests are claims until validated
  by an independently governed identity and execution-attestation service.
- Matching outputs establish repeatability for the pinned run pair only, not
  general scientific validity, causal truth, or universal reproducibility.
- Integration with CampaignEvidenceRegistry remains a separate governed step;
  this assessor does not register evidence or promote claims.

Run pytest tests/test_alr_independent_reproduction.py. Exact-head CI and an
independent clean-checkout reproduction are required.
