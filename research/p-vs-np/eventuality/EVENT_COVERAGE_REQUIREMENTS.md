# Eventuality coverage requirements

Measure detection, classification, handling, evidence persistence, recovery and governance independently. An event is not covered because it appears in Markdown or JSON.

For each dimension d: C_d = passing applicable event tests / applicable events. Report numerator, denominator, exclusions and rationale. A conservative aggregate is CΩ = C_detection × C_classification × C_handling × C_recovery, but publish every factor so a weak factor cannot be hidden. Report evidence and governance coverage separately.

Coverage ledger fields: event_id, applicability, implementation reference, test reference, last tested commit, detection/classification/handling/evidence/recovery/governance statuses, residual gap, owner and review date. Allowed statuses: NOT_IMPLEMENTED, NOT_TESTED, PASS, FAIL, BLOCKED, NOT_APPLICABLE with rationale. Unknown is not PASS.

Critical events require 100% applicable implementation, positive/negative tests, evidence capture and recovery/terminal-path tests before merge. Any failed critical event blocks acceptance. A documentation-only entry never counts as executable coverage.

After each repair, recompute TGA-Ω structural, connectivity, evidence, transition and verification gaps. A code addition closes a gap only after its test and evidence pass at the exact head commit.
