# TKI-Ω Phase 6: reproduction acceptance policy prototype

Standalone Python 3.9+ module. Run `python -m unittest discover -v` in this directory.
`assess` evaluates supplied claim evidence, version-bound reproduction attestations,
independent researcher/institution identifiers, and pending revalidation tasks.
It returns an acceptance decision with reasons. At least one distinct external
institution is required by default. Thresholds count institutions, not records.

This is a policy prototype, not a scientific verifier. It does not authenticate
identities, inspect artifacts, validate scientific sufficiency, resolve conflicts,
check other failed reproductions, or fetch authoritative pending tasks. The
caller must supply verified identities and complete, current records, and enforce
the decision at the point of use. It does not integrate with Phase 5, SQLite,
TECT, GitHub, or the six-campaign workflow. No independent reproduction has been
performed by these synthetic unit tests. Prior phase source was not available
in this session; compatibility is unverified.
