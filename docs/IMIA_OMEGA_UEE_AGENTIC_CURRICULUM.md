# IMIA Ω∞ — Universal Eventuality Engineering Curriculum

**Version:** 1.0.0  
**Status:** Proposed curriculum specification; delivery, execution and competency acceptance are pending.  
**Prerequisite process:** [IMIA Ω∞ Agentic UEE Execution Process](IMIA_OMEGA_UEE_AGENTIC_EXECUTION_PROCESS.md)

## 1. Purpose and completion standard

This 36-week, 12-milestone curriculum develops practitioners and governed agents capable of discovering, modeling, testing, recovering from and evidencing eventualities across IMIA. It is not a claim that the corresponding runtime capabilities already exist.

A learner completes a milestone only when its required artifact is produced, its acceptance tests pass on an exact commit, and an assessor independent of the learner/implementation author accepts the evidence. Attendance, generated prose, model confidence, test counts without denominators, and self-assessment do not constitute completion.

**Program completion is competency-based, not calendar-based.** The 36-week schedule is a planning baseline; blocked or failed gates extend the schedule.

## 2. Non-negotiable governance

1. Preserve canonical E001–E160 identities, the separate 140 operational scenario namespace, and all module-local namespaces.
2. Treat proposed classes as noncanonical candidates until reviewed against repository authority.
3. Reuse existing event, occurrence, evidence and TECT-X authorities; do not create shadow registries or stores.
4. Bind every result to repository, commit SHA, schema/catalog digests, environment and tool versions.
5. Keep OBSERVED, INFERRED and UNKNOWN distinct. Unknown is not a pass.
6. Separate patch authorship, test execution, independent reproduction and acceptance authority.
7. Fail closed on missing/revoked authorization, ambiguous writes, provenance mismatch or evidence-persistence failure.
8. No autonomous merge, protected-branch mutation, consequential external action or scientific-claim promotion.

## 3. Curriculum map — 12 milestones / 36 weeks

| Milestone | Weeks | Competency | Required capstone artifact | Exit evidence |
|---|---:|---|---|---|
| M1 Foundations and taxonomy | 1–3 | Distinguish canonical events, candidate concepts, operational scenarios and occurrences | Authority inventory and namespace collision report | IDs preserved; every candidate disposition explicit |
| M2 TGA-Ω topology | 4–6 | Analyze structural, functional, temporal, dependency, constraint, causal, evidence, recovery, governance and learning gaps | Source-backed event/component graph and gap register | Every asserted edge has provenance; unknowns explicit |
| M3 Agent architecture | 7–9 | Design bounded agents with typed contracts, scoped tools and durable identities | Agent contract set and orchestration trace | Permission, timeout, retry, budget and handoff tests |
| M4 Scenario engineering | 10–12 | Generate deterministic, risk-ranked and interaction-aware scenarios | Versioned scenario corpus and coverage plan | Positive, negative, boundary and interaction cases |
| M5 Adversarial engineering | 13–15 | Test hostile inputs, authorization, concurrency and distributed faults | Threat model and adversarial test dossier | Security and fail-closed assertions pass |
| M6 Diagnosis and repair | 16–18 | Reproduce failures, isolate causes and propose minimal repairs | Root-cause report and reviewable patch | Regression test reproduces original failure and passes after repair |
| M7 Verification and formal assurance | 19–21 | Apply unit, property, mutation, fuzz and formal methods appropriately | Verification dossier with proof obligations | Exact-head results; limitations and unproven claims stated |
| M8 Durable recovery | 22–24 | Design idempotency, checkpoints, replay, rollback and compensation | Fault-injection and recovery report | Crash, duplicate, timeout, partial-commit and ambiguous-write tests |
| M9 ResearchOS / TECT assurance | 25–27 | Preserve provenance, contradictions, counterexamples and governed decisions | Evidence graph and TECT-X decision request | No self-certification; authorization boundary demonstrated |
| M10 Learning and drift control | 28–30 | Convert failures into regression knowledge and invalidate stale evidence | Regression/benchmark update with dependency impact analysis | Stale evidence rejected; regression reproduces failure |
| M11 Cross-domain transfer | 31–33 | Transfer the method without assuming domain equivalence | Two-domain comparative assurance dossier | Domain assumptions, oracles and limits reviewed independently |
| M12 Integrated assurance | 34–36 | Operate an end-to-end controlled campaign | Full campaign dossier and independent audit | All critical gates accepted; residual risks and blocked items disclosed |

## 4. Required structure for every module

Each of the 48 modules (four per milestone) must publish:
- learning objectives and prerequisite competencies;
- repository paths and exact source authority;
- a runnable lab or explicitly labeled design-only exercise;
- starter fixture, expected oracle and negative/boundary cases;
- commands to reproduce the exercise in a clean environment;
- machine-readable results and evidence digest;
- failure modes, recovery exercise and security considerations;
- rubric with observable pass/fail criteria;
- assessor identity/role and independence declaration;
- known limitations and links to follow-on modules.

A module without a runnable lab must be labeled **DESIGN_ONLY** and cannot satisfy a runtime competency.

## 5. Assessment and scoring

The program uses a 100-point rubric. The following dimensions are scored by evidence, not narrative quality:

| Dimension | Weight |
|---|---:|
| Taxonomy fidelity and identity preservation | 10 |
| Eventuality discovery and classification | 10 |
| TGA-Ω traceability and gap analysis | 10 |
| Agent contract and authority discipline | 10 |
| Scenario quality and coverage denominators | 10 |
| Adversarial/security verification | 10 |
| Diagnosis, repair and regression quality | 10 |
| Recovery and replay correctness | 10 |
| Provenance, independent reproduction and TECT governance | 15 |
| Reproducibility, documentation and residual-risk disclosure | 5 |
| **Total** | **100** |

**Pass conditions:** at least 85/100 overall; at least 70% in every dimension; 100% completion of critical safety and governance controls; no unresolved critical failure; independent assessor acceptance. A high aggregate cannot compensate for a failed critical gate.

Assessment levels:
- **0 — No evidence:** missing, unrepeatable or contradicted.
- **1 — Described:** design exists, execution absent.
- **2 — Demonstrated:** tests pass on stated commit, but independent reproduction absent.
- **3 — Reproduced:** independent clean-environment reproduction succeeds.
- **4 — Accepted:** authorized assessor accepts the bounded claim and residual-risk record.

Do not convert these levels into claims of mathematical proof, universal coverage or production readiness.

## 6. Evidence record contract

Each module result must include at minimum:
`program_version`, `module_id`, `learner_or_agent_id`, `repository`, `commit_sha`, `source_digests`, `environment`, `commands`, `test_ids`, `passed`, `failed`, `skipped`, `not_applicable`, `evidence_refs`, `assessor`, `independence_statement`, `decision`, `limitations`.

Coverage is always reported as numerator / denominator with exclusions and rationale. A missing denominator is an invalid coverage claim. Evidence must be invalidated or revalidated when any relevant source, schema, policy, dependency or implementation changes.

## 7. Independent assessment and appeal

- The author cannot be the sole verifier or assessor of their own implementation.
- High-risk capstones require a fresh checkout and independently selected test cases.
- Shared implementation, operator, environment or dependencies are recorded as independence limitations.
- Disagreement, irreproducibility or evidence mismatch yields INCONCLUSIVE, REVALIDATE, ESCALATE or BLOCKED under the existing TECT-X policy; it never silently becomes PASS.
- Learners may challenge an assessment with counterevidence. The appeal is reviewed by an assessor not involved in the original decision.

## 8. Capstones

1. **Taxonomy steward:** reconcile candidate concepts without changing canonical IDs.
2. **Agent team:** build a bounded multi-agent workflow with durable receipts and permission tests.
3. **Adversarial laboratory:** demonstrate fail-closed behavior under malformed, hostile and conflicting inputs.
4. **Recovery laboratory:** reproduce crash/duplicate/ambiguous-write cases and prove bounded recovery behavior.
5. **Epistemic assurance campaign:** produce a provenance-linked dossier with independent reproduction and TECT-X decision request.

All capstones remain non-production exercises unless separately authorized and deployed through the repository's existing governance.

## 9. Program release gates

| Gate | Required condition | Failure disposition |
|---|---|---|
| G0 Source integrity | Exact commit and source digests captured | BLOCKED |
| G1 Curriculum integrity | All modules, objectives and artifacts mapped | REVALIDATE |
| G2 Lab integrity | Fixtures and oracles are versioned and reproducible | BLOCKED |
| G3 Test integrity | Exact-head results include failures/skips/denominators | REJECT or REVALIDATE |
| G4 Independent verification | Separate assessor reproduces critical results | BLOCKED |
| G5 Governance | Human/host approvals and existing TECT-X policy honored | BLOCKED |
| G6 Release | Residual risks, limitations and evidence dossier accepted | ACCEPT only within reviewed scope |

## 10. 10/10 definition and honest status

The curriculum specification is considered design-complete only when every module has mapped objectives, labs, oracles, rubrics, evidence requirements, governance boundaries and independent assessment criteria. The **implemented program** is 10/10 only after all 48 modules are executable or explicitly design-only, required tests and CI pass on the exact head, high-risk exercises are independently reproduced, and all critical gates are accepted.

**Current status:** curriculum specification authored in this PR. The 48 executable labs, module-level machine-readable assessment records, automated curriculum validator, runtime integration, CI evidence and independent assessment are not yet implemented or verified. Do not report the program as complete.
