# IMIA Ω — Integrated Multidisciplinary Intelligence Architecture

IMIA Ω is an evidence-aware software architecture for representing scientific systems, identifying structural gaps, generating testable hypotheses, and tracking verification across disciplines.

**Release scope:** executable reference implementation (v0.1.0). This is not a general scientific-intelligence system and does not automatically establish scientific truth.

## Pipeline

Observe → Represent → Validate → Analyze → Generate hypotheses → Verify → Preserve

The initial vertical slice includes versioned scientific-system contracts, graph topology, observed-versus-target gap analysis, bounded hypothesis templates, evidence-gated claim states, JSON reports, and a CLI.

The first five domain metadata adapters cover mathematics, physics, chemistry, biology, and engineering. They provide initial schema-level checks, not full scientific solvers or discipline-grade validators. See [Domain Adapters](docs/DOMAIN_ADAPTERS.md). Typed observations now capture measured quantities, timestamps, methods, evidence references, and optional standard uncertainty. Traceability checks connect observations, calibration records, and claims to registered evidence IDs. An initial independent-component uncertainty budget uses first-order root-sum-of-squares propagation. These features check structure and declared assumptions, not scientific support. See [Observations and Traceability](docs/OBSERVATIONS_AND_TRACEABILITY.md) and [Uncertainty and Calibration](docs/UNCERTAINTY_AND_CALIBRATION.md).

## Quick start

Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
imia demo
pytest
```

Windows: `.venv\\Scripts\\activate`.

## CLI

```bash
imia demo
imia validate examples/biology_observed.json
imia analyze examples/biology_observed.json examples/biology_target.json --out report.json
```

## Architecture

See [Architecture](docs/ARCHITECTURE.md), [Scientific State Model](docs/SCIENTIFIC_STATE_MODEL.md), [Verification Policy](docs/VERIFICATION_POLICY.md), [Evidence and Units](docs/EVIDENCE_AND_UNITS.md), [Observations and Traceability](docs/OBSERVATIONS_AND_TRACEABILITY.md), [Uncertainty and Calibration](docs/UNCERTAINTY_AND_CALIBRATION.md), [Domain Adapters](docs/DOMAIN_ADAPTERS.md), and [Roadmap](docs/ROADMAP.md).

## Scientific limitations

The target system must be supplied explicitly. The v1 gap score is a transparent heuristic, not a universal scientific distance and is not calibrated across disciplines. Graph relationships do not establish causality. Generated hypotheses are proposals, not findings. A SHA-256 digest supports content-integrity checking but does not establish authenticity or truth. Domain adapters preserve discipline-specific metadata boundaries but do not establish scientific validity.

The initial evidence record and SI unit registry are limited foundations; they do not authenticate sources or replace domain-grade metrology. See [Evidence and Units](docs/EVIDENCE_AND_UNITS.md). The included datasets are synthetic software demonstrations only. Do not use demo output for clinical, safety-critical, engineering, or policy decisions.

## Development

```bash
ruff check .
pytest
```

Contributions require tests, provenance for external data, documented assumptions, and limitations. See [CONTRIBUTING.md](CONTRIBUTING.md).
