# IMIA Ω — Integrated Multidisciplinary Intelligence Architecture

IMIA Ω is an evidence-aware software architecture for representing scientific systems, identifying structural gaps, generating testable hypotheses, and tracking verification across disciplines.

**Release scope:** executable reference implementation (v0.1.0). This is not a general scientific-intelligence system and does not automatically establish scientific truth.

## Architecture at a glance

The diagram shows how a scientific question becomes an auditable result. Arrows indicate information flow, not automatic scientific validation.

```mermaid
flowchart TD
    A["Scientific problem + target"] --> B["Represent state · TOPOS / UMDG"]
    B --> C["Identify gaps · TGA"]
    C --> D["Select method · MMRE"]
    D --> E["Generate candidate · ADE"]
    E --> F["Independent recheck · FVIE"]
    F --> G["Preserve run artifact · RSMI"]
    H["Evidence, observations and uncertainty"] --> B
    H --> F
    F -->|Insufficient evidence| I["Review or revise"]
    I --> B
    classDef input fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    classDef analysis fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    classDef verify fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef review fill:#fef3c7,stroke:#d97706,color:#78350f
    class A,H input
    class B,C,D,E analysis
    class F,G verify
    class I review
```

## Domain adapter layer

```mermaid
flowchart LR
    A["Scientific state"] --> B["Shared graph and evidence contracts"]
    B --> C["Domain metadata adapters"]
    C --> D["Metadata warnings"]
    B --> E["Gap analysis and verification"]
    D --> E
    classDef core fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef domain fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f
    class A,B,E core
    class C domain
    class D warn
```

Adapters cover mathematics, physics, chemistry, biology, engineering, neuroscience, medicine, astronomy, earth and environmental sciences, economics, cognitive science, materials science, and information science. They check selected metadata requirements; they do not certify scientific validity. See [extended domain adapters](docs/EXTENDED_DOMAIN_ADAPTERS.md).

## Pipeline

Observe → Represent → Validate → Analyze → Generate hypotheses → Verify → Preserve

The foundation includes versioned scientific-system contracts, graph topology, observed-versus-target gap analysis, bounded hypothesis templates, evidence-gated claim states, JSON reports, and a CLI.

Domain metadata adapters cover the disciplines listed above. Typed observations capture measured quantities, timestamps, methods, evidence references, and optional standard uncertainty. Traceability checks connect observations, calibration records, and claims to registered evidence IDs. The uncertainty budget implements first-order root-sum-of-squares for declared independent components. These features check structure and declared assumptions, not scientific support.

## IMIA 1.0 bounded end-to-end workflow

**Register problem → represent structure (TOPOS/UMDG) → select method (MMRE) → generate candidate (ADE) → independently recheck (FVIE) → preserve run artifact (RSMI).**

~~~bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
imia demo
imia validate examples/biology_observed.json
imia analyze examples/biology_observed.json examples/biology_target.json --out report.json
imia solve examples/bounded_integer_optimization.json --out run-artifact.json
pytest
~~~

The integrated workflow currently supports finite bounded integer variables and linear integer objectives/constraints, using exhaustive enumeration with a configurable state budget. See docs/END_TO_END_WORKFLOW.md for its contract, rationale, and limitations.

## Architecture and implementation docs

- docs/ARCHITECTURE.md
- docs/SCIENTIFIC_STATE_MODEL.md
- docs/VERIFICATION_POLICY.md
- docs/EVIDENCE_AND_UNITS.md
- docs/OBSERVATIONS_AND_TRACEABILITY.md
- docs/UNCERTAINTY_AND_CALIBRATION.md
- docs/DOMAIN_ADAPTERS.md
- docs/END_TO_END_WORKFLOW.md
- docs/ROADMAP.md

## Scientific limitations

The target system must be supplied explicitly. The v1 gap score is a transparent heuristic, not a universal scientific distance and is not calibrated across disciplines. Graph relationships do not establish causality. Generated hypotheses are proposals, not findings. A SHA-256 digest supports content-integrity checking but does not establish authenticity or truth. Domain adapters preserve discipline-specific metadata boundaries but do not establish scientific validity.

The bounded optimizer is exact only for the declared finite integer search space and encoded linear model. It is not a general-purpose solver. Included datasets are synthetic software demonstrations only. Do not use demo output for clinical, safety-critical, engineering, financial, or policy decisions.

## Development

~~~bash
ruff check .
pytest
python -m unittest discover -s tests -p "test_workflow.py" -v
~~~

Contributions require tests, provenance for external data, documented assumptions, and limitations. See CONTRIBUTING.md.
