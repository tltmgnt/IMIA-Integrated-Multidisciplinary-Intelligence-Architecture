# IMIA Milestone 215 — All-Sciences Research Campaign

## Campaign charter

**Mission:** establish a coordinated, evidence-aware research program across the sciences. IMIA will map established knowledge, expose uncertainties and structural gaps, generate falsifiable hypotheses, support reproducible experiments and analyses, and preserve independently reviewable evidence.

**Campaign ID:** `all-sciences-2026`

**Initial portfolio:** 13 domain campaigns, 100+ discipline tracks (exact count generated from the versioned catalog), and 12 research stages per domain campaign.

## Scientific coverage

1. Formal sciences — mathematics, statistics, logic, theoretical computer science, information theory, systems science, operations research.
2. Physical sciences — physics, astronomy, astrophysics, optics, acoustics, plasma, nuclear, condensed matter.
3. Chemical and material sciences — chemistry subdisciplines, biochemistry, materials science, nanoscience.
4. Earth and space sciences — geology, geophysics, geochemistry, meteorology, oceanography, hydrology, glaciology, planetary science, remote sensing.
5. Life sciences — molecular and cell biology, genetics/genomics, evolution, ecology, microbiology, neuroscience, developmental and systems biology, bioinformatics.
6. Health and medicine — clinical research, public health, epidemiology, pharmacology, toxicology, nursing, dentistry, veterinary medicine, health services, nutrition.
7. Agricultural and food sciences — agronomy, soils, plant/animal science, forestry, fisheries, food science, agricultural economics, precision agriculture.
8. Environmental and climate sciences — environmental science, climate, conservation, environmental chemistry/health, sustainability, biogeography, carbon cycle.
9. Engineering sciences — mechanical, electrical, civil, chemical, aerospace, biomedical, industrial, robotics, controls, manufacturing, energy.
10. Computing and information sciences — computer science, AI/ML, cybersecurity, software engineering, HCI, data science, distributed systems, computational science.
11. Social sciences — economics, sociology, political science, anthropology, human geography, demography, communication, education, organizations, criminology.
12. Behavioral and cognitive sciences — psychology, cognitive science, behavioral economics, linguistics, decision science, learning sciences, neuropsychology, human factors.
13. Interdisciplinary sciences — complexity, networks, computational biology, biophysics, astrobiology, digital health, science of science, risk, translational research.

The catalog is a transparent starting taxonomy, not an exhaustive ontology. It is designed for versioned extension, and research may span multiple domains.

## Standard campaign lifecycle

1. Question formulation and scope.
2. State-of-knowledge review with source provenance.
3. System representation and variable/assumption registration.
4. TGA-Ω gap analysis.
5. Falsifiable hypothesis generation.
6. Preregistered protocol, methods, and acceptance criteria.
7. Data, materials, calibration, ethics, and permissions.
8. Experiment, observation, simulation, or formal analysis.
9. Counterexample search and red-team challenge.
10. Reproducibility and independent replication.
11. Independent domain-expert review.
12. Synthesis, publication, and versioned evidence archive.

## Evidence and governance

- Separate observations, source claims, model assumptions, hypotheses, computational outputs, experimental results, and interpretations.
- Bind every result to methods, data/material versions, toolchain, environment, provenance, and limitations.
- Record null, negative, contradictory, failed, and inconclusive results.
- Use domain-specific standards, ethics, safety, privacy, and regulatory gates.
- Require qualified human review where scientific interpretation or high-impact decisions are involved.
- No generated hypothesis is a discovery. No simulation alone establishes empirical validity. No benchmark score establishes truth.
- Preserve separate states for workflow completion, evidence support, independent reproduction, formal verification, and scientific acceptance.

## Current execution status

This milestone creates a portfolio plan only:
- 13 domain campaigns generated.
- Every registered discipline receives a research track.
- 12 lifecycle stages are planned for each domain.
- All stage states begin at PLANNED.
- Evidence and findings counts begin at zero.
- No external datasets, laboratory experiments, literature reviews, simulations, or scientific discoveries are claimed as completed.

## Implementation

- `src/imia/science_portfolio_campaign_215.py`
- `tests/test_science_portfolio_campaign_215.py`

Example:

```python
from imia.science_portfolio_campaign_215 import (
    create_all_sciences_campaign, campaign_dashboard, portfolio_manifest
)

portfolio = create_all_sciences_campaign("all-sciences-2026")
dashboard = campaign_dashboard(portfolio)
manifest = portfolio_manifest(portfolio)
```

The manifest is a machine-readable plan, not a results dossier.

## Limitations and next work

This initial campaign does not automatically harvest literature, access institutional datasets, launch laboratory experiments, run domain-specific simulation suites, manage ethics approvals, or assign authenticated researchers. These require separately integrated tools, permissions, validated protocols, and human governance.

Next milestones should add a campaign intake/priority engine, domain-specific evidence schemas and connectors, a cross-domain knowledge graph, experiment orchestration, and a portfolio dashboard that reports actual execution and evidence states.
