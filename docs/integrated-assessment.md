# Integrated semantic and execution assessment

`assess_integrated` combines the proof-obligation registry, semantic review
registry and a caller-supplied execution assessment. It checks the original
statement against the obligation, the source digest, the obligation identity,
and the formal representation declared in the execution binding.

A passing review gate means only that the supplied target review is accepted
and the supplied execution assessment is consistent with the declared binding.
It does not establish mathematical equivalence, authenticate execution evidence,
or prove a theorem. The caller must establish that the execution actually
checked the supplied formal statement and that the evidence is trustworthy.
The report retains NOT_ASSESSED proof validity and does not mutate state.

The existing obligation assessment validates the registry and reports the
dependency closure as unresolved. This gate reviews only the named obligation;
it does not establish that its dependencies have passed review or been proved.
Missing, stale, conflicting, rejected and inconclusive reviews block the gate.
