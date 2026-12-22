# Structural proof-gap analysis

`analyze_gaps(items, root)` builds on the validated obligation frontier.
It reports reachable obligations, their direct dependencies and the distinct
transitive downstream obligations that depend on them. Results are sorted by
descending downstream count, with stable ID tie-breaking.

All obligations are treated as unresolved in this structural view. The report
does not infer missing mathematical lemmas, interpret evidence as acceptance,
or change obligation state. It returns NOT_ASSESSED for proof validity.
An investigation priority is not a proof or a verification decision.

Run `python -m unittest discover -s tests -p test_proof_gap.py -v`.
