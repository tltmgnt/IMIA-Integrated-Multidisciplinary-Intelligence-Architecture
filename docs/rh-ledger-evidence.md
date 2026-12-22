# Zeta-series ledger evidence

The adapter links a catalog entry to a draft candidate using the existing
source-matched ledger, checks the exact registered statement, and attaches a
candidate-bound rational computation and replay. It does not promote status.

Call build_series_ledger(entries, sources, specifications, strategies,
candidate_id, k, n). The candidate must be present in the linked catalog and
its statement must equal SERIES_STATEMENT. Replay with replay_series_ledger
and the same independently supplied inputs. A matching report establishes
reproducibility, not mathematical proof or source authenticity.

Source digests and locators are caller supplied; the caller must verify the
actual source bytes and whether the source supports the statement. The bound
is an elementary result for integer k >= 2, not a proof of RH. The test source
digest is a fixture. The adapter is separate from the general replay registry.
