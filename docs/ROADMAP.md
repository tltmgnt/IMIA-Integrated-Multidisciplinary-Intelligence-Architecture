# Roadmap

## Completed

- [x] Versioned shared scientific-system contract.
- [x] Graph topology and observed-versus-target gap analysis.
- [x] Bounded hypothesis templates with explicit proposed status.
- [x] Evidence-gated claim lifecycle.
- [x] Typed evidence provenance record.
- [x] Initial SI unit registry and dimensional compatibility checks.
- [x] Initial metadata adapters for mathematics, physics, chemistry, biology, and engineering.
- [x] Typed observation records with measurement units, timestamps, methods, evidence references, and optional standard uncertainty.
- [x] Referential integrity checks linking observations and claims to evidence records.
- [x] Initial first-order uncertainty budgets for independent components.
- [x] Typed instrument calibration records and calibration-to-evidence reference checks.

## Next

1. Implement correlated uncertainty and covariance-aware propagation.
2. Add derived-quantity unit algebra and nonlinear propagation safeguards.
3. Connect calibration validity and uncertainty budgets to observation records.
4. Add reproducible computational experiment records and deterministic replay tests.
5. Add source authentication, versioned registries, and benchmark datasets.
6. Add domain-specific validation integrations and cross-domain semantic mapping contracts.

## Release discipline

A completed uncertainty calculation means the declared mathematical model and
assumptions were applied; it does not establish that the model, input data,
calibration, or scientific interpretation is correct.
