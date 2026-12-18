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

## Next

1. Add uncertainty budgets and propagation policies for derived quantities.
2. Connect traceability checks to end-to-end analysis reports and persisted scientific-system records.
3. Add source authentication, versioned registries, and calibration records.
4. Add domain-specific validation integrations (proof assistants, scientific
   computing libraries, curated chemistry/biology registries, and engineering
   verification records).
5. Add benchmark datasets with provenance, baselines, and adversarial cases.
6. Add cross-domain mapping contracts that preserve units, semantics, causal
   assumptions, and validation boundaries.

## Release discipline

A completed adapter or traceability check means its documented metadata and
referential-integrity checks exist; it does not mean that IMIA can solve,
authenticate, or validate the underlying scientific claim.
