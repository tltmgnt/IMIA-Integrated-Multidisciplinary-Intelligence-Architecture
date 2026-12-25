# IMIA Ω Research Paper — Submission Package

This directory contains the manuscript source and reproducibility/evaluation materials for an architecture and research-software paper.

## Scope and publication status

This is a **submission-development package**, not a claim of journal acceptance or a completed empirical evaluation. The manuscript describes implemented capabilities at the documented scope and marks proposed contributions and unmeasured evaluation hypotheses accordingly. It does not claim solutions to the six Millennium Prize Problems.

## Contents

- manuscript/main.tex: compilable LaTeX manuscript.
- manuscript/references.bib: bibliography.
- contributions.md: formal contribution and evidence matrix.
- figures/architecture.tex: TikZ architecture figure.
- figures/evidence_lifecycle.tex: TikZ claim/evidence lifecycle figure.
- evaluation/protocol.md: preregistration-oriented evaluation protocol.
- supplementary/README.md: supplementary-material inventory and release checklist.
- supplementary/preregistration.yaml: machine-readable study plan template.
- Makefile: reproducible LaTeX build commands.

## Build

Requires TeX Live with latexmk, pdflatex, BibTeX, TikZ, booktabs, tabularx, amsmath, hyperref, and enumitem.

~~~bash
cd research/paper
make pdf
~~~

The build writes manuscript/main.pdf. The PDF is a derived artifact; commit or release it only after source and references are frozen.

## Citation discipline

Use a release tag or immutable commit for software citations. The repository snapshot used while preparing this package was 90600c78891219c9d8371e764ecdbfea42f50bd0; it is a preparation baseline, not a frozen archival release. Update the software citation to the final release identifier before submission.

## Required before submission

1. Verify every implementation statement against the exact release commit.
2. Run the evaluation protocol and report actual results, including null and negative findings.
3. Archive raw data, environment lock, logs, outputs, and hashes.
4. Obtain independent reproduction and domain-expert review.
5. Complete author names, affiliations, funding, conflicts, ethics, and data/software availability statements.
6. Confirm bibliography metadata and venue-specific formatting.
