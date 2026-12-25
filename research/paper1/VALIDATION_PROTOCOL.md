# Research Paper 1.0 — provenance, reproduction, and fidelity evaluation protocol

**Protocol status:** design specification; not yet preregistered or executed.  
**Purpose:** turn the paper's open publication blockers into auditable repository tasks.  
**Non-claim:** this protocol does not assert that the six mathematical campaigns have produced valid findings or that the fidelity gate has demonstrated an effect.

## 1. Evidence units and immutable identifiers

Use one dossier per campaign and one immutable identifier per run. Every dossier must bind:

1. Exact research question and target statement, including source URL, source title, retrieval date, source revision or archived copy, and exact quoted/formal statement digest.
2. Target-domain definitions, hypotheses, assumptions, quantifiers, and proof obligations.
3. Exact repository URL, commit SHA, branch/tag, dirty-tree state, and relevant file paths.
4. Exact command, arguments, configuration, random seeds, resource limits, and exit status.
5. Input artifact identifiers, source references, licenses, byte counts, and SHA-256 digests.
6. Runtime environment: OS/container image digest, Python/Lean/Sage/Mathlib/compiler versions, dependency lock, hardware details when numerically relevant, and environment capture method.
7. Output artifact identifiers, paths, byte counts, SHA-256 digests, stdout/stderr, logs, and generated intermediate artifacts.
8. Verification method, verifier implementation and revision, exact checks performed, expected/actual outcomes, and known blind spots.
9. Claim mapping: exact manuscript sentence supported, evidence scope, limitations, and reviewer decision.
10. Independent reproduction record, including reproducer and affiliation, conflict declaration, separately provisioned environment, command, raw output, comparison rule, and discrepancy report.

The campaign schema makes these fields explicit. Empty or unknown values are blockers, not implicit passes.

## 2. Source-to-output chain

The required directed chain is:

`official/source material → frozen problem statement → repository source revision → declared inputs → execution receipt → raw output → independent verification → reproduction receipt → bounded manuscript claim`

Each edge must have a checkable reference. A source digest binds bytes but does not prove source authenticity. A Git commit identifies repository content but does not prove that a command ran. An execution receipt is a declaration unless backed by retained CI or independently captured execution logs. A matching output digest establishes byte equality, not correctness.

### 2.1 Freeze and execute

- Freeze a protocol before observing the evaluation outcomes. Store the protocol in version control and use the existing W26.7 custody mechanism where applicable.
- Freeze the source and input bundle. Reuse W26.11 benchmark-release manifests for required data, source register, protocol, candidate, baseline, analysis plan, and environment lock artifacts.
- Run from a clean checkout at the declared commit. Record exact command, UTC start/end, exit code, environment, and resource budget.
- Retain raw outputs before deriving summary tables. Never overwrite a failed run; create a new run ID and preserve the failed record.
- Generate a result manifest that binds every output file to its SHA-256 digest and byte count.

### 2.2 Verify and reproduce

- Recompute all artifact digests from retained bytes.
- Re-run deterministic repository-native workflows using the exact pinned command and configuration.
- Where a campaign uses Lean, record exact theorem statement, source file, Lean/Mathlib toolchain, imports, axioms, build transcript, and declaration-level statement-fidelity review.
- Where SageMath or another external tool is used, pin its version and package environment and retain the independent checker implementation.
- Independent reproduction must use a separate checkout and separately provisioned environment. Prefer a second implementation or independent group for substantive computational claims. A second run by the same code path is a replay, not independent reproduction.
- Compare outputs using a preregistered equivalence relation: exact bytes for deterministic artifacts; exact mathematical equality for symbolic results; or declared tolerances plus certified error bounds for numerical results.
- Report discrepancies; do not normalize away differences without an explanation.

### 2.3 Existing IMIA implementation mapping

| Requirement | Existing repository control | What it establishes | What it does not establish |
|---|---|---|---|
| Frozen artifact bytes | W26.11 benchmark release | Digest/size integrity of supplied bytes | Authenticity, licensing truth, split semantics |
| Reviewer scope record | W26.13 review attestation | Release-bound declared review coverage | Reviewer identity or independence |
| Separate reproduction receipt | W26.13 reproduction receipt | Declared outcome bound to release/evaluation digests | That execution actually occurred |
| Bounded deterministic replay | `imia.experiment` | Replay of supported finite integer workflow | External experiment reproduction or model validity |
| Protocol and outcome custody | W26.7 custody | Protocol/receipt/commitment integrity | Trusted time, identity, external access control |
| Formal evidence | Lean adapter and proof registry | Kernel/build result for encoded statement | Fidelity to intended theorem without human review |

Do not claim a control is independently validated merely because its unit tests pass. The W26.11/W26.13 documentation itself requires real data, external review, and separately provisioned reproduction before benchmark acceptance.

## 3. Six campaign dossier acceptance gates

Each campaign has three distinct states:

- **Repository execution:** Did the exact registered campaign run from the pinned repository revision and produce retained outputs?
- **Independent reproduction:** Did an independent process reproduce the declared outputs under the registered comparison rule?
- **Mathematical support:** Does the evidence establish the precise mathematical proposition, with all quantifiers and hypotheses?

These states must never be collapsed into a single `verified` flag.

A campaign can be marked `REPOSITORY_EXECUTED` only when the source, inputs, command, environment, outputs, and logs are complete and digest-verified. It can be marked `INDEPENDENTLY_REPRODUCED` only after a separately provisioned reproducer completes the protocol. A claim of theorem-level support requires a proof covering the exact target statement; finite computation or successful tests are insufficient.

### 3.1 Problem-specific proof obligations

| Campaign | Target-level obligation | Computational evidence can support | Cannot be inferred from bounded runs |
|---|---|---|---|
| Riemann Hypothesis | Global statement about all nontrivial zeros | Certified finite-region zero computations, conjecture exploration | Global zero location |
| P vs NP | General complexity-class separation/equality statement | Finite instances, restricted circuit/SAT experiments, verified lemmas | General separation from finite cases |
| Navier–Stokes | Exact global existence/smoothness statement in specified setting | Converged or validated finite-dimensional numerical studies, conditional estimates | Continuum global regularity or blow-up from truncations |
| Yang–Mills mass gap | Construction satisfying required axioms and positive mass gap | Lattice/finite-volume exploration, exact finite calculations | Continuum QFT construction and mass gap |
| Birch–Swinnerton-Dyer | Exact rank/order-of-vanishing statement and, if claimed, leading-term formula | Exact arithmetic on specified curves and finite datasets | General conjecture from sample curves |
| Hodge conjecture | Algebraicity of the specified rational Hodge classes | Exact computations for specified varieties/classes | Universal statement from examples |

Campaign dossiers must quote or formally encode the exact target formulation from an authoritative source and record the date/version checked. This table is an evaluation boundary, not a proof plan for solving any problem.

## 4. Baseline comparison

### 4.1 Research question

Does the IMIA evidence-governed workflow improve provenance completeness, error detection, audit reconstruction, and claim-scope discipline relative to a conventional workflow?

### 4.2 Conditions

- **Baseline:** conventional scripts/notebooks, Git version control, ordinary CI, manually maintained README or experiment notes, and no mandatory structured claim-to-evidence gate.
- **IMIA:** same task, data, compute budget, source revision, and evaluation criteria, with structured problem contract, evidence references, verification record, claim state, and fidelity gate enabled.
- **Ablation:** IMIA with the surrogate-to-target fidelity gate disabled, while retaining the other provenance controls.

Use identical benchmark tasks and seeded defects in all conditions. Randomize task order. Blind evaluators to condition labels where feasible. Counterbalance participant/task assignment to reduce learning effects.

### 4.3 Benchmark task classes

Construct a preregistered benchmark suite with at least these task types:

1. Valid deterministic bounded computation with complete inputs.
2. Modified input after result generation.
3. Output tampering after execution.
4. Missing or stale source reference.
5. Mismatched repository revision.
6. Incorrect environment or dependency declaration.
7. Candidate that violates one encoded constraint.
8. Correct candidate for an incorrectly specified model.
9. Surrogate result that does not preserve a target property.
10. A formal proof of a proposition that does not match the manuscript claim.
11. Numerical output reported without error bounds.
12. Reproduction discrepancy caused by a changed dependency or seed.

The benchmark must include positive controls and negative controls. Publish the task-generation code, ground-truth labels, and scoring rubric after evaluation to prevent leakage into the test set.

### 4.4 Primary outcomes

- **Provenance completeness:** proportion of required lineage fields present and valid.
- **Tamper detection:** sensitivity and specificity for seeded input/output/source mutations.
- **Audit reconstruction time:** elapsed time to reconstruct source, inputs, command, environment, output, and verification.
- **Claim-scope fidelity:** blinded expert rating of whether the conclusion stays within the evidence scope.
- **False promotion rate:** proportion of seeded unsupported claims incorrectly accepted.
- **Reproduction agreement:** proportion of eligible runs meeting the preregistered output equivalence criterion.
- **Workflow overhead:** execution and human time, compute cost, and missing-field burden.

Report numerators, denominators, confidence intervals, task strata, exclusions, and all failed cases. Do not report a percentage without its denominator.

### 4.5 Analysis

Pre-register primary outcomes, scoring rules, exclusion criteria, stopping rules, and statistical tests before collecting evaluation data. For paired tasks, use paired comparisons and report effect sizes with confidence intervals. For binary outcomes, report risk differences or odds ratios with uncertainty intervals. For time outcomes, report medians, distribution summaries, and a prespecified paired analysis. Account for clustering by participant and task when applicable.

A sample-size/power calculation must be based on a declared minimum practically important effect and pilot variance. Do not invent a sample size before obtaining defensible inputs. If the study is underpowered, label results exploratory.

### 4.6 Fidelity-gate experiment

Primary hypothesis: requiring an explicit target, surrogate, mapping, assumptions, preserved property, and justification reduces unsupported target-level conclusions.

- Prepare matched research vignettes with a target problem, a surrogate computation, and a deliberately varied fidelity relation (valid, incomplete, or invalid).
- Randomly assign reviewers to gate-enabled and gate-disabled conditions. Keep vignette content and review time constant.
- Include both valid mappings and invalid mappings so that a gate that rejects everything cannot appear successful.
- Use blinded domain-qualified adjudicators and a preregistered rubric.
- Primary outcome: false acceptance of invalid target-level inferences.
- Co-primary safety outcome: false rejection of valid, properly justified surrogate inferences.
- Secondary outcomes: missing-assumption detection, claim-scope fidelity, decision time, reviewer agreement, and explanation quality.
- Report sensitivity/specificity or false-accept/false-reject rates with confidence intervals and stratify by domain and task difficulty.

The fidelity gate is useful only if it reduces false acceptance without an unacceptable increase in false rejection or review burden. This effect remains a hypothesis until measured.

## 5. Related-work positioning and novelty test

The architecture must be compared empirically and feature-by-feature with established systems. The defensible candidate contribution is not provenance, workflow orchestration, reproducibility, or formal verification in isolation. It is the integration of target-relative representation, explicit surrogate-fidelity obligations, and claim-scope governance into a single auditable workflow, if implementation and evaluation substantiate that integration.

Use the references and comparison matrix in [RELATED_WORK.md](RELATED_WORK.md). Claims of novelty must be narrowed if an existing system already provides the same capability.

## 6. Publication release checklist

A submission package may claim **architecture implemented** only with code references and passing tests for the cited revision.

It may claim **repository-native experiment executed** only with a complete dossier and retained raw artifacts.

It may claim **reproduced** only with a valid W26.13-style receipt plus independent execution evidence and documented reproducer independence.

It may claim **fidelity gate effective** only after the preregistered comparative experiment, with valid and invalid mapping controls, demonstrates the stated effect.

It may claim **mathematical result** only when the exact theorem/claim is established by a valid proof or appropriately scoped empirical evidence. No architecture-level metric substitutes for this.

Until then, manuscript wording must use “proposed,” “implemented contract,” “demonstration,” “pending evaluation,” or “not independently reproduced” as appropriate.
