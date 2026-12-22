# Formal review gate

`assess` replays the discovery report, checks the certificate and regenerated
Lean export, and consults the latest persisted execution for the certificate.
It reports PENDING, CHECKED_LOCAL, MISMATCH or UNRESOLVED. The scope is
coefficient-list equality, not an arbitrary theorem.

`record_review` requires CHECKED_LOCAL and a reference to the exact latest
execution digest for ACCEPTED reviews, then delegates to the discovery review
registry. Other review validation remains in that registry. Rejection and
further testing can be recorded without a successful execution.

This is an opt-in bridge, not a security boundary: direct registry writes
bypass it. Local execution records, the Lean executable and database must be
trusted. Digests do not authenticate them. A later execution can change the
assessment; review history is not automatically invalidated. The bridge does
not claim independently authenticated formal proof or a Millennium solution.

Tests mock Lean execution. A real toolchain run and transactional review
invalidation remain future work.
