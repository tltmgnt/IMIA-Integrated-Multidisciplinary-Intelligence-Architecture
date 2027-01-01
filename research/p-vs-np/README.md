# P versus NP — IMIA Research Workspace

**Status:** open research program. No solution is claimed.

Initial priority: structural analysis of SAT. Parallel routes: circuit complexity, proof complexity, and verification-to-computation. The program investigates both P=NP and P!=NP, with no assumption that either outcome is established.

## Established background

- P is a subset of NP.
- SAT is NP-complete under polynomial-time many-one reductions.
- Therefore P=NP if and only if SAT has a deterministic polynomial-time decision algorithm.

These facts do not resolve the open problem.

## Workspace

- [RESEARCH_CONTINUITY_REGISTER.md](RESEARCH_CONTINUITY_REGISTER.md) — index of prior P vs NP campaigns, Paper1 evidence and obligations, W27.43/W27.54–W27.67 Lean/Rust artifacts, integration status, and remaining continuity gaps.


- [UNIVERSAL_EVENTUALITY_MATRIX.md](UNIVERSAL_EVENTUALITY_MATRIX.md) — PR #978 DRAT assurance matrix across input, parsing, RUP/RAT, state, formal soundness, Rust, independent verification, Lean, security, performance, CI, and governance.
- [EVENTUALITY_SCHEMA.json](EVENTUALITY_SCHEMA.json) and [EVENTUALITY_TRACEABILITY.csv](EVENTUALITY_TRACEABILITY.csv) — machine-readable tracking contract and prioritized traceability seed.
- [DRAT_SPECIFICATION_PROFILE.md](DRAT_SPECIFICATION_PROFILE.md) — grammar and compatibility decisions; currently a draft.
- [E17_PINNED_DRAT_TRIM_REFERENCE.md](E17_PINNED_DRAT_TRIM_REFERENCE.md) — merged pinned-reference three-way differential verification and assurance limits.
- [E18_DRAT_PROFILE_CONFORMANCE.md](E18_DRAT_PROFILE_CONFORMANCE.md) — deterministic grammar/profile conformance campaign; draft.
- [E18_EVENTUALITIES_MATRIX.md](E18_EVENTUALITIES_MATRIX.md) — requirement-to-evidence matrix and initial runner-termination diagnosis.
- [DRAT_FAILURE_INJECTION_PLAN.md](DRAT_FAILURE_INJECTION_PLAN.md) — adversarial and resource-failure campaign.
- [DRAT_INDEPENDENT_VERIFICATION_PLAN.md](DRAT_INDEPENDENT_VERIFICATION_PLAN.md) — pinned drat-trim/rate differential protocol.
- [DRAT_LEAN_SOUNDNESS_PLAN.md](DRAT_LEAN_SOUNDNESS_PLAN.md) — formal theorem and Rust-refinement obligations.
- [ACCEPTANCE_GATES.md](ACCEPTANCE_GATES.md) — release gates and current evidence gaps.

- DEFINITIONS.md — canonical definitions and quantifier discipline.
- CLAIM_REGISTER.json — machine-readable claims and epistemic states.
- SAT_STRUCTURAL_ANALYSIS.md — initial technical protocol.
- CIRCUIT_COMPLEXITY.md — circuit lower-bound route.
- PROOF_COMPLEXITY.md — proof-system route.
- VERIFICATION_TO_COMPUTATION.md — verifier transformation route.
- manuscript/P_VS_NP_RESEARCH_PAPER.md — working manuscript.

## SAT Structural Engine Ω

- [SAT_STRUCTURAL_ENGINE_OMEGA_V1.md](SAT_STRUCTURAL_ENGINE_OMEGA_V1.md) — first executable DIMACS structural descriptor, normalization audit, and explicit epistemic/complexity limitations.
- `src/imia/p_vs_np_sat_structure.py` — dependency-free parser and exploratory incidence/primal feature extractor.
- Regression coverage: `tests/test_p_vs_np_sat_structure.py`.

## Clay curriculum and TGA-Ω programme

- [CLAY_CURRICULUM_36_WEEK.md](CLAY_CURRICULUM_36_WEEK.md) — mathematician-level 12-milestone / 36-week Clay-focused curriculum, dual equality/separation routes, ten work packages, TGA-Ω gap vector, and TECT-X gates.
- [CLAY_CURRICULUM.json](CLAY_CURRICULUM.json) and [CLAY_CURRICULUM.schema.json](CLAY_CURRICULUM.schema.json) — machine-readable curriculum contract and schema. Regression coverage: `tests/test_p_vs_np_clay_curriculum.py`.

## ResearchOS / TECT assurance

Problem intake → exact representation → literature and assumption register → candidate theorem/invariant → counterexample search → proof obligations → independent review → formal verification where suitable → evidence-based claim decision.

Claim states: PROPOSED, UNDER_REVIEW, SUPPORTED_WITHIN_DECLARED_SCOPE, FORMALLY_VERIFIED, INDEPENDENTLY_REPRODUCED, REJECTED, INCONCLUSIVE.

A bounded search cannot prove an unrestricted lower bound. Passing software tests is not a mathematical proof. A Lean build is not sufficient unless the formal statement faithfully matches the intended theorem.

## Engineering boundary

Use Rust for executable parsing, normalization, deterministic experiment orchestration, certificate checking, and reproducible pipelines where implemented. Use Lean for formal definitions and proofs. Python may support exploratory analysis. Every experiment must record toolchain, inputs, seeds, budgets, and raw outputs.

No component in this workspace is represented as a general SAT solver or a solution to P versus NP.

## Validation integration dependency

The repository-wide test suite includes UEM-to-TGA adapter tests that import `imia.uem_scenario_engine`, introduced by PR #1281. This SAT structural-engine branch is temporarily based on `feat/uem-omega-scenario-engine` to validate against that prerequisite. After #1281 merges, retarget this PR to `main` and rerun the complete exact-head suite. This sequencing does not imply a dependency of the SAT structural algorithm itself on UEM.
