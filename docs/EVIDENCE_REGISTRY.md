# ISVEE Ω — Evidence sufficiency and external reproduction metadata

The evidence registry module evaluates a supplied manifest against an exact artifact digest and registry version. It checks a validity interval, declared distinct researcher and institution, reproduction outcome and evidence reference, and a review bound to the reproduction records. An explicit caller-provided reviewer allowlist is required.

## Use
Read a snapshot from TemporalRegistry, select the node's artifact and version, then call `assess_evidence(manifest, artifact, version, now=aware_datetime, authorized_reviewers={"reviewer-id"})`. Separately evaluate the registry dependency gate and local reproduction engine. Reassess after changes or expiry; this function does not persist or automatically invalidate records.

## Boundaries
METADATA_REQUIREMENTS_MET means only that supplied metadata passes these checks. It does not authenticate identities, establish institutional independence, fetch or verify evidence bytes, establish scientific sufficiency, or authorize scientific acceptance. The caller must independently verify the evidence and reviewer identity. The artifact digest is a content pin, not a signature. The function always returns scientific_validation=false. The caller must supply a trustworthy clock and reviewer allowlist. No background expiry worker or durable evidence storage is implemented.

## Tests
Run `PYTHONPATH=src python -m unittest discover -s tests -p 'test_evidence_registry.py'`. Tests cover expiry, changed evidence, self-reproduction, unauthorized review and missing records. CI execution must be verified separately.
