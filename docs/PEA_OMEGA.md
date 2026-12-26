# PEA-Ω — Psychometric Epistemic Assurance

## Purpose

PEA-Ω is a measurement adapter for IMIA's existing recursive TGA-Ω∞ output.
It measures declared gap dimensions and, when independently adjudicated
observations are supplied, descriptive calibration and multi-rater agreement.
It does not replace TGA, authenticate evidence, infer causality, establish
construct validity, or authorize claim-state transitions.

## Architecture and boundaries

- TGA-Ω∞ compares caller-supplied current and target graph states and
  recursively analyzes explicitly declared subgaps.
- PEA-Ω summarizes dimensions in complete TGA reports and evaluates separately
  supplied evaluator observations.
- ResearchOS remains the evidence and provenance system of record.
- TECT-X remains the governance authority for claim-state transitions.

The adapter refuses incomplete recursive TGA reports. It binds its output to
the canonical SHA-256 digest of the exact TGA report and emits a separate
measurement digest. A digest establishes byte-level consistency relative to
the supplied payload; it does not authenticate the source or reviewer.

## Measured dimensions

| Dimension | Source fields | Interpretation |
|---|---|---|
| Structural | Missing/extra nodes | Count of declared node differences |
| Connectivity | Missing/extra edges | Count of declared edge differences |
| Constraint | Constraint mismatches | Count of declared constraint mismatches |
| Evidence | Evidence gaps | Count of unmet declared evidence-status labels |
| Descriptive invariant | Invariant deltas | Count of changed descriptive graph invariants |
| Dynamic | Not available in TGA v1 report | Explicitly NOT_ASSESSED |
| Causal | Not inferred by TGA v1 | Explicitly NOT_ASSESSED |

Counts are diagnostic item counts, not severity, probability, causal effect,
or a universal distance. They are not summed into an uncalibrated composite
score. Parent and child gap definitions may overlap; callers must avoid
interpreting totals as unique global defects when definitions overlap.

## Statistical methods

### Calibration

The calibration function computes the Brier score and equal-width expected
calibration error (ECE) from caller-supplied probability/outcome pairs.
Each populated bin includes an observed-rate Wilson interval. The Wilson
interval describes the bin's observed outcome proportion; it is not an
interval for ECE or a guarantee of calibration. ECE depends on binning and
sample composition. Calibration evidence should use held-out cases and
independently adjudicated outcomes.

### Inter-rater reliability

The reliability function computes Fleiss' kappa for a rectangular
item-by-rater matrix with at least two raters. It reports undefined cases
explicitly. Kappa is sensitive to prevalence and marginal distributions;
agreement is not correctness, validity, or truth. The initial implementation
does not claim multi-session test-retest reliability or handle missing ratings.

## API

```python
from imia.pea_omega import build_measurement

measurement = build_measurement(
    tga_report,
    measurement_id="study-001",
    calibration_cases=[
        {"probability": 0.8, "outcome": 1},
        {"probability": 0.3, "outcome": 0},
    ],
    evaluator_ratings=[
        ["supported", "supported", "uncertain"],
        ["rejected", "rejected", "rejected"],
    ],
)
```

Run TGA first, then measure its complete report:

```bash
imia tga examples/pea_omega/research_gap.json --out tga-report.json
python -m imia.pea_omega tga-report.json --measurement-id study-001 --calibration-cases examples/pea_omega/calibration_cases.json --ratings examples/pea_omega/evaluator_ratings.json --out pea-report.json --evidence-out pea-evidence.json --evidence-id pea-study-001 --source-id IMIA:TGA:research-assurance --locator sha256:<TGA_REPORT_DIGEST> --collected-at 2026-12-26T00:00:00+00:00 --reviewer reviewer-001
pytest tests/test_tga_omega.py tests/test_pea_omega.py
ruff check src/imia/pea_omega.py tests/test_pea_omega.py
```

Optional calibration cases are a JSON array of objects with probability
and binary outcome fields. Optional evaluator ratings are a rectangular
JSON matrix (one row per item, one column per rater).

## ResearchOS evidence bridge

The `to_evidence_record` adapter validates the PEA measurement digest and
wraps the measurement as a typed ResearchOS `EvidenceRecord`. The caller must
supply the evidence ID, source ID, locator, collection timestamp, and optional
reviewer. This registers a traceable measurement artifact; it does not
authenticate the caller, assess the evidence, or alter a claim state.

## Versioned measurement contract

Schema: imia.pea.measurement.v1.

The record includes measurement ID, source TGA schema and digest, dimension
measurements, calibration statistics, inter-rater reliability, governance
limitations, and a canonical measurement digest. The digest is an integrity
identifier, not a digital signature or authenticated timestamp.

## Rust boundary

The std-only Rust crate at rust/pea_omega defines typed contract enums and
validation invariants for downstream Rust consumers. The Python module is the
current executable statistical reference implementation. Cross-language
serialization and differential conformance are future work; the Rust crate
does not claim to execute the statistical estimators.

## Non-promotion and assurance invariants

- PEA records are advisory only.
- Claim promotion is always NOT_AUTHORIZED.
- Incomplete TGA analysis is rejected.
- Dynamic and causal gaps remain NOT_ASSESSED rather than inferred.
- Missing calibration or rater data are NOT_PROVIDED, not zero.
- Evidence authenticity, scientific truth, construct validity, and independent
  reproduction are never asserted by this adapter.
- No PEA result performs or authorizes a TECT-X transition.

## Validation status

Unit tests validate deterministic software behavior, input validation,
dimension mapping, digest binding, and non-promotion safeguards. Synthetic
fixtures do not establish psychometric validity or empirical improvement.
Independent adjudication, preregistered held-out studies, test-retest
reliability, reviewer authentication, and production integration remain open.
