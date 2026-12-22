# Polynomial generalization (G6–G8)

Run `python -m imia.generalization_gap_report` in the installed project.

The input is an exact integer polynomial coefficient certificate. The workflow checks the certificate, constructs a replayable argument for equality of evaluations at every integer, and reports outstanding G6–G8 review obligations.

For example, equal coefficients of 1+2x+x² and (1+x)² imply equal evaluations for every integer, provided the polynomial expansion is established. This module accepts coefficient lists, not symbolic expressions: the expansion must be supplied and independently justified. It does not discover that expansion.

The argument uses the mathematical rule that equal terms remain equal under multiplication and finite summation. Its domain is all integers, not a finite sample. The generated argument is a template, not a machine-checked formal proof. The translation is between coefficient representation and evaluation; no general cross-theory translator is implemented. Sample evaluation is illustrative only.

Run `python -m unittest discover -s tests` for the suite. Tests include tampering, unequal coefficients, domain validation and the distinction between sample checks and universal proof. The gap report deliberately leaves all three obligations unreviewed. No registry discharge or Millennium Prize Problem solution is claimed.
