# Eventuality coverage requirements

Measure detection, classification, handling, evidence persistence, recovery and governance independently. An event is not covered because it appears in Markdown or JSON.

For each dimension d: C_d = passing applicable event tests / applicable events. Report numerator, denominator, exclusions and rationale. A conservative aggregate is CΩ = C_detection × C_classification × C_handling × C_recovery, but publish every factor so a weak factor cannot be hidden. Report evidence and governance coverage separately.

Coverage ledger fields: event_id, applicability, implementation reference, test reference, last tested commit, detection/classification/handling/evidence/recovery/governance statuses, residual gap, owner and review date. Allowed statuses: NOT_IMPLEMENTED, NOT_TESTED, PASS, FAIL, BLOCKED, NOT_APPLICABLE with rationale. Unknown is not PASS.

Critical events require 100% applicable implementation, positive/negative tests, evidence capture and recovery/terminal-path tests before merge. Any failed critical event blocks acceptance. A documentation-only entry never counts as executable coverage.

After each repair, recompute TGA-Ω structural, connectivity, evidence, transition and verification gaps. A code addition closes a gap only after its test and evidence pass at the exact head commit.


## Executable coverage reference

The Rust assurance module provides a typed coverage ledger with independent detection, classification, handling, evidence, recovery, and governance statuses. A PASS requires an implementation reference, test reference, and exact 40-character tested commit. A NOT_APPLICABLE event requires an exclusion reason and all six dimensions marked NOT_APPLICABLE. Applicable events cannot silently exclude individual dimensions. The aggregate product is reported only when all four core denominators are nonzero; every component fraction remains authoritative.

The Rust API is a coverage-accounting primitive, not a populated 160-event coverage report. Until event-specific implementation/test references are recorded and exact-head checks pass, inventory entries remain NOT_TESTED or NOT_IMPLEMENTED.


## Module 13 coverage disposition

The M13-11 through M13-18 integration rows are tracked separately from the 160 canonical event catalog. A TECT event emitted as `UNCLASSIFIED` does not become canonical E001–E160 coverage. Count a dimension only after an exact-head test demonstrates detection, classification, handling, evidence persistence, recovery/terminal behavior, and governance for that row. At present all M13 dimensions are NOT_TESTED or NOT_IMPLEMENTED; no numerator is claimed.
