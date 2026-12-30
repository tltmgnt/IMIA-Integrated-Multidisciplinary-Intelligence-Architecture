# FI-012 — Required CI job evidence

## Contract

The validation-failure triage engine now checks declared `required_jobs` for
each exact-PR-head workflow record. A declared required job is satisfied only
when a corresponding job record exists and its conclusion is `success`.

The evaluator fails closed when:
- required job metadata is absent;
- a declared job is missing from the observed job records;
- a required job is skipped;
- a required job has any non-success conclusion; or
- the required-job declaration itself is malformed or duplicated.

## Evidence binding

Only workflow records whose `head_sha` exactly matches the open PR head are
considered. A successful workflow summary cannot override a missing, skipped,
or failed declared required job. The finding blocks acceptance and identifies
the missing/non-success job names.

## Compatibility and limitations

Legacy snapshots that do not declare `required_jobs` retain their existing
workflow-level interpretation. To obtain per-job assurance, the evidence
collector must supply an explicit reviewed required-job list and the complete
job records from the GitHub Actions API.

This is a snapshot evaluator. It does not query GitHub, authenticate the
snapshot, establish branch protection policy, infer which jobs should be
required, or prove the semantic correctness of successful jobs. A caller must
obtain the required-job contract from an authoritative reviewed policy.

## Regression coverage

The tests inject missing, skipped, failed, and unavailable job records while
the enclosing workflow summary is green. Every such case remains BLOCKED.
