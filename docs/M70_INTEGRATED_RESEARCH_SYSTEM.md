# M70 — Integrated Research System Ω

## Purpose

M70 connects the M64–M69 research components behind one persistent campaign API.
It closes the previous integration gap without pretending that generated content,
runner completion, or a review label is equivalent to scientific knowledge.

## Integrated path

1. **M68 QUESTION** — convert registered unresolved inputs into ranked candidate questions.
2. **M64 HYPOTHESIS** — compare supplied competing hypotheses against supplied observations.
3. **M65 / M66 EXPERIMENT DESIGN** — use model-conditional information gain or an existing adaptive session.
4. **M67 TRANSFER** — register source findings, propose receiving-domain hypotheses, and optionally assess target observations.
5. **M69 EXECUTION** — invoke the explicitly injected execution runner under M69's declared budget.
6. **M69 EVIDENCE REVIEW** — invoke the explicitly injected review runner, apply a fail-closed TECT gate, and record assurance decisions.
7. **M59 PROVENANCE** — link every completed stage record to a persistent campaign session and prior stage.

## API

\`IntegratedResearchSystem(database_path, execution_runner, review_runner, claim_transition=None)\`

- \`create_campaign(campaign_id, initial_context=None)\`
- \`run(campaign_id, policy=LoopPolicy())\`
- \`history(campaign_id)\`
- \`assurance_history(campaign_id)\`
- \`close()\`

The context keys and payload shapes are documented in the module docstring. Inputs are explicit JSON-compatible records. M64, M65, M67, and M68 engines are called directly rather than simulated by a generic stage callback. M66 is used when \`adaptive_session_id\` identifies a previously configured M66 session.

## TECT gate and claim transitions

A review can request a claim transition, but M70 calls the transition adapter only when the supplied TECT record has:
- \`decision = AUTHORIZED\`
- a non-empty \`review_id\`
- one or more non-empty \`evidence_refs\`
- \`independent_review = true\`
- \`counterexamples_considered = true\`
- a non-empty declared \`scope\`

If any condition is absent, the requested transition is blocked and a proposed terminal evidence status is downgraded to \`UNVERIFIED\`. No transition callback means no claim transition is performed.

This is a fail-closed interface contract, not cryptographic authentication or proof that the review itself was independent. The TECT record is caller-supplied. The transition adapter must enforce the target claim lifecycle's own rules.

## Persistence and limitations

M70 uses SQLite-backed M64–M69 stores and the M59 immutable provenance graph. Stage records retain outputs and negative results in M69 history; assurance decisions are separately recorded. Provenance references remain caller-supplied and are not authenticated.

The external execution and review runners remain injected. M70 does not sandbox arbitrary code, guarantee OS-level resource isolation, independently collect data, prove mechanisms, or establish universal truth. M65/M66 scores depend on caller-supplied priors and likelihoods. M64 assessments depend on caller-supplied predictions and observations. M67 transfer scores are descriptive.

## Validation

Ten regression tests cover M68/M64/M65/M67 component invocation, full-cycle orchestration, multi-cycle record isolation, provenance recording, TECT fail-closed behavior, claim-transition gating, budget accounting, and invalid assurance references. Tests must be run in the repository environment and CI results assessed independently.
