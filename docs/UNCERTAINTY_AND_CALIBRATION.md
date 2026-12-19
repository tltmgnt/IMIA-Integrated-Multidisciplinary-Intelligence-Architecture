# Uncertainty Budgets and Calibration Records

## Uncertainty budgets

`UncertaintyBudget` stores named standard-uncertainty components, their
sensitivity coefficients, output name/unit, and explicit assumptions. The
combined standard uncertainty is calculated using first-order root-sum-of-
squares (RSS):

`u_c(y) = sqrt(sum((c_i * u_i)^2))`

where `u_i` is an input standard uncertainty and `c_i` is its sensitivity
coefficient (a local derivative for a differentiable measurement model).

`propagate_sum_difference` exposes this calculation for sums, differences,
and locally linearized functions.

## Calibration records

`CalibrationRecord` records the instrument, calibration interval, reference
standard, method, standard uncertainty, evidence references, and optional
laboratory metadata. It checks required fields, timezone-aware timestamps,
chronological validity interval, and a finite non-negative uncertainty.

## Assumptions and limitations

- Input uncertainty components are assumed mutually independent.
- The propagation is first-order and may be inaccurate for strongly nonlinear
  models or large uncertainties.
- Correlations/covariances, probability distributions, Monte Carlo methods,
  Type A/Type B classification, coverage factors, and expanded uncertainty
  are not yet implemented.
- The output unit is declared by the caller; this module does not derive units
  from arbitrary equations.
- A calibration record is a structured assertion, not proof that a calibration
  occurred or that the reference standard is traceable. Its evidence links
  must be checked and reviewed independently.


## Covariance-aware propagation

`propagate_covariance` accepts standard uncertainties, sensitivity
coefficients, and a covariance matrix and computes the first-order result
`u_c(y) = sqrt(J C J^T)`. It validates matrix dimensions, finite values,
symmetry, diagonal consistency, and positive semidefiniteness.

The caller must identify the model linearity as `locally_linear`,
`unknown`, or `strongly_nonlinear`. Strongly nonlinear models are
rejected unless the caller explicitly opts into a first-order approximation.
Unknown or overridden nonlinear cases carry a warning in the result.

This remains a first-order local approximation. It does not estimate
nonlinearity, infer covariance from raw observations, or replace Monte Carlo
or distribution-based propagation when those methods are required.
