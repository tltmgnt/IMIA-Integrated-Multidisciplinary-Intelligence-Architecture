# Formal contribution and evidence matrix

This matrix separates the proposed contribution from its implementation evidence and the additional evidence required for a defensible publication claim.

| ID | Contribution | Type | Current implementation evidence | What it establishes | What it does not establish | Publication gate |
|---|---|---|---|---|---|---|
| C1 | Integrated research workflow linking registration, representation, method selection, candidate generation, rechecking, and artifact preservation | Software architecture | docs/END_TO_END_WORKFLOW.md; CLI and workflow tests | A bounded executable vertical slice exists | General scientific workflow completeness or domain validity | Pin release; reproduce CLI workflow from clean environment |
| C2 | Explicit separation of encoded-problem verification and target validity | Assurance policy | Workflow acceptance boundary; docs/VERIFICATION_POLICY.md | Documentation and status semantics distinguish computational checks from scientific acceptance | That users consistently interpret statuses correctly | User study / seeded misinterpretation experiment |
| C3 | Target-relative structural and evidence-gap representation | Conceptual/methodological | Scientific-state and gap-analysis modules/docs | A structured representation and heuristic analysis path exist | Universal metric properties, causal meaning, calibrated cross-domain score | Formalize per-domain metrics; construct reference cases; evaluate calibration |
| C4 | Evidence-linked claim lifecycle and provenance requirements | Governance architecture | Verification policy, evidence references, claim schemas | Workflow safeguards require evidence references and preserve declared status | Evidence quality, authenticity, or truth | Adversarial evidence-quality audit and reviewer agreement study |
| C5 | Bounded deterministic experiment record and replay | Reproducibility mechanism | docs/COMPUTATIONAL_EXPERIMENTS.md; replay tests | Supported bounded workflow can be re-executed and retained digests/event chain checked | Reproducibility of arbitrary code, external experiments, or scientific models | Independent clean-run reproduction; tamper and environment tests |
| C6 | Formal-check evidence pathway | Formal-methods integration | formal/README.md; Lean workflow | A formal project is compiled/checked under its pinned toolchain | Fidelity of formal statement to informal claim; correctness of external assumptions | Audit theorem statements, imports, axioms, and proof dependencies |
| C7 | Surrogate-to-target fidelity gate | Proposed methodological contribution | Manuscript definition and evaluation hypothesis H1 | A testable protocol is specified | Reduced overclaiming or improved research quality | Preregistered controlled evaluation against baseline |
| C8 | Cross-domain research portfolio | Demonstration plan | Millennium research registry and campaign documentation | Domain-specific plans/proof obligations can be organized | Solutions or new theorems for the six open problems | Validate each campaign separately; independent domain-expert review |

## Claim strength ladder

1. **Documented:** repository documentation states a capability.
2. **Implemented:** code exists and targeted tests pass at a pinned commit.
3. **Reproduced:** an independent execution reproduces the result under a declared protocol.
4. **Validated:** independent evidence supports the intended interpretation within a declared scope.
5. **Generalized:** a theorem or justified argument establishes broader applicability.

Do not promote a claim to a higher level without the corresponding evidence. CI success supports software-quality claims only for the checks actually run.
