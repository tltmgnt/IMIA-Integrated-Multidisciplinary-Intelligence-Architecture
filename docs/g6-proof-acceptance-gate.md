# G6 proof acceptance gate

`assess_acceptance` returns an advisory eligibility result without changing claim status. It checks registry validity, execution integrity and identity, successful Lean result, exact claim text, an explicit axiom allowlist, and a separately recorded approved correspondence review.

The default allowlist is empty. The gate accepts only the recognized Lean axiom-report format; absent or unrecognized reports fail closed. A reviewer must differ from the specification reviewer. Referenced assumptions must be active.

This is a preliminary policy gate, not a trusted proof checker. A digest does not authenticate a record, reviewer identity is not authenticated, and matching proposition text does not establish semantic correspondence. Review and execution evidence must be independently trusted. The gate does not establish that a Millennium Problem is solved or promote any claim. Future work includes authenticated evidence, stronger theorem-statement binding, independent replay, and assumption dependency closure.
