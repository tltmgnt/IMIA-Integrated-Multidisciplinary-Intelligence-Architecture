# M48 — Alternate computational reproduction engines Ω

The six M46 probes now have alternative computational paths for selected
observables. These are implementation-level checks, not independent external
reproduction or proof. The operator, environment and random generator may be
shared. No campaign is automatically promoted in the M47 registry.

## Run

```python
import json
from imia.domain_probes import run_six_domain_probe_cycle
from imia.alternate_probe_cycle import compare_cycle

cycle = run_six_domain_probe_cycle("m48-example")
comparison = compare_cycle(cycle)
print(json.dumps(comparison, indent=2, allow_nan=False))
```

The result includes per-campaign observables, primary and alternate digests,
comparison tolerances, and a cycle comparison digest. Save both the original
cycle and comparison JSON to preserve inputs and outputs. This API returns
records in memory; it does not persist or authenticate them.

## Alternative paths

- Riemann: trigonometric real/imaginary sums with compensated summation.
- Burgers: separately expressed periodic finite-difference update.
- Yang–Mills: complex link products rather than angle sums.
- Hodge: nonzero minors and chain composition on the fixed triangle.
- BSD: quadratic character point counting rather than enumerating all y.
- P vs NP: Boolean tuple enumeration rather than integer masks.

## Limits

Only selected observables are compared. Numerical results use explicit
absolute and relative tolerances; the comparison is not exact full-output
equality. Randomized probes use the same seeded Python PRNG to reconstruct
the instance, so this does not independently validate the random generator.
These implementations are not externally audited or independently operated.
A matching comparison is not a proof, a full M47 reproduction artifact, or
a solution of any Millennium Prize Problem. Formal checks, independent
operators, adversarial reviews and expert review remain pending.

Tests are authored but require execution in CI. The primary SAT generator
requires at least three variables for its three-distinct-variable clauses.
