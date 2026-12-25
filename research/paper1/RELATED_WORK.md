# Related work and comparative positioning

This document is a comparison framework for IMIA Research Paper 1.0. It is not a claim that IMIA is novel merely because it combines familiar components. The final manuscript must cite the relevant primary specifications and compare implemented behavior against them on common tasks.

## Systems and standards

| System / work | Established contribution | Relationship to IMIA | Required comparison |
|---|---|---|---|
| W3C PROV-DM / PROV-O | Interoperable provenance model for entities, activities, agents, and derivations | IMIA records research questions, representations, runs, evidence, and claims; PROV mapping should be evaluated rather than claiming replacement | Export a representative IMIA run to PROV and test whether lineage, agents, and derivations are preserved |
| RO-Crate | JSON-LD packaging for research data, software, workflows, and contextual metadata | Natural packaging/interchange target for IMIA supplementary artifacts | Produce an RO-Crate for one campaign and measure metadata coverage and portability |
| Snakemake | Reproducible, rule-based workflow execution with dependency tracking | Can execute pipeline steps; IMIA's distinct proposed concern is claim/evidence scope and fidelity governance | Same workflow: compare execution reproducibility, provenance coverage, and audit effort |
| Nextflow | Portable, scalable dataflow workflow execution, often containerized | Strong execution/orchestration baseline; not to be portrayed as lacking workflow provenance | Same workflow and container: compare run portability and claim-to-evidence traceability |
| Whole Tale | Reproducible computational environments and executable research objects | Relevant for packaging and replay of computational analyses | Compare environment capture, artifact access, and reconstruction by an external reviewer |
| ReproZip | Captures dependencies and execution environment for computational reproducibility | Complementary execution-capture approach | Test whether IMIA artifacts plus ReproZip improve reconstruction or reduce missing dependencies |
| MLflow Tracking | Tracks machine-learning runs, parameters, metrics, and artifacts | Relevant experiment-tracking baseline for ML-oriented campaigns | Compare run metadata completeness, artifact lineage, and claim-level scope records |
| Lean 4 / Mathlib | Kernel-checked formal proofs in a foundational type theory and mathematical library | IMIA can preserve references to proof-check evidence; it cannot replace proof assistants | Compare exact theorem statement, imported axioms, proof artifact, and statement-to-manuscript fidelity |

## Candidate architectural distinction

The defensible candidate distinction is the explicit coupling of:

1. a target-relative research representation and gap ledger;
2. a typed chain from source and assumptions through execution artifacts and verification; and
3. a claim-governance/fidelity gate that prevents a result on a surrogate or bounded model from being promoted to a broader target claim without an explicit justification.

This is an integration hypothesis, not an established novelty result. Each element has prior art. The paper should claim a contribution only if a feature audit and benchmark show that the combination provides a measurable capability not already available through straightforward composition of existing systems.

## Required primary references

1. W3C, *PROV-DM: The PROV Data Model*, W3C Recommendation, 2013. https://www.w3.org/TR/prov-dm/
2. W3C, *PROV-O: The PROV Ontology*, W3C Recommendation, 2013. https://www.w3.org/TR/prov-o/
3. Research Object Crate, *RO-Crate Specification*. https://www.researchobject.org/ro-crate/
4. Köster, J. and Rahmann, S., “Snakemake—a scalable bioinformatics workflow engine,” *Bioinformatics* 28(19), 2012. https://doi.org/10.1093/bioinformatics/bts480
5. Di Tommaso, P. et al., “Nextflow enables reproducible computational workflows,” *Nature Biotechnology* 35, 316–319, 2017. https://doi.org/10.1038/nbt.3820
6. Brinckman, A. et al., “Computing environments for reproducibility: Capturing the whole tale,” *Future Generation Computer Systems* 94, 854–867, 2019. https://doi.org/10.1016/j.future.2018.10.012
7. Chirigati, F., Shasha, D., and Freire, J., “ReproZip: Computational reproducibility with ease,” *Proceedings of the 2013 ACM SIGMOD Workshop on Data Science*, 2013. https://doi.org/10.1145/2484838.2484840
8. MLflow, *Tracking*. https://mlflow.org/docs/latest/ml/tracking/
9. Lean FRO, *The Lean Language Reference*. https://lean-lang.org/doc/reference/latest/

## Novelty audit checklist

Before submission, for each claimed feature record: (a) exact IMIA code path and tests, (b) closest existing equivalent, (c) whether the capability is native or composed from dependencies, (d) measurable difference, (e) limitations, and (f) an independent reviewer assessment. If no measurable distinction remains, describe it as an integration or engineering contribution, not a novel algorithm or theory.
