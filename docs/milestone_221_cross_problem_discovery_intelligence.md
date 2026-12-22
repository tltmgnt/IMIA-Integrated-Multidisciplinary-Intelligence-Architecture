# IMIA Milestone 221 — Creative Human Temporal Topological Gap Analysis and Cross-Problem Discovery Intelligence

## Objective

Move from transferring research methods to proposing new mathematical research directions. The engine consumes validated method-transfer records, experiment outcomes, counterexamples, and explicit evidence gaps across the six Millennium Problem campaigns.

## Inputs and discovery logic

- A digest-valid Milestone 219 transfer ledger.
- A digest-valid Milestone 220 validation portfolio whose experiment records resolve to the supplied transfer records.
- Explicit `EvidenceGap` records identifying a target campaign, missing evidence types, and optional supporting references.

Only transfers in `ACCEPTED_FOR_REUSE` can seed experiment-derived hypotheses. The engine maps reported outcomes to research prompts:

| Finding | Hypothesis direction |
|---|---|
| IMPROVED | Extension/generalization |
| NO_IMPROVEMENT | Boundary conditions |
| REGRESSED | Structural incompatibility |
| COUNTEREXAMPLE_FOUND | Invariant or conjecture-scope refinement |
| INCONCLUSIVE | Measurement and experiment design |

Evidence-gap prompts can be generated even where no accepted transfer exists. Such hypotheses are explicitly marked as unconnected gaps.

## Human, temporal, and topological dimensions

Each hypothesis records its target campaign, source-to-target relation, transfer type, evidence lineage, temporal phase (reported result, post-reproduction, or gap identified), assumptions, counterexamples, and a proposed next experiment. Human review is mandatory. The ordinal 0–5 confidence heuristic is for prioritization only and is explicitly not a probability.

Hypothesis states are evidence-gated: `PROPOSED → UNDER_REVIEW → SUPPORTED`, with subsequent adjudication states `REFUTED`, `INCONCLUSIVE`, or `BLOCKED` available only through sequential review. The generator itself emits only `PROPOSED`.

## Six-campaign coverage

The portfolio reports hypothesis counts for every registered Millennium campaign, identifies covered and uncovered campaigns, counts evidence gaps and counterexample links, and provides a SHA-256 digest. A zero count means no supplied input generated a hypothesis; it is not evidence that no research direction exists.

## Trust and scientific boundaries

- Experiment outcomes and evidence references are caller-reported; this engine does not independently authenticate them.
- The engine does not execute experiments, prove lemmas, establish conjectures, or verify mathematical truth.
- Hypothesis generation is heuristic and may produce unproductive, false, or underspecified directions.
- Counterexamples are retained as contradicting evidence rather than suppressed.
- No hypothesis is automatically promoted or accepted.
- LLMs may optionally draft candidate wording downstream, but deterministic validation, human authorization, and independent proof checking must remain separate.
- Proof invariant remains `NOT_VERIFIED`; theorem resolution remains `NOT_ASSESSED`; `claim_state_mutated=False`.

## Test scope

Eighteen synthetic unit tests cover outcome mapping, counterexample retention, gap generation, six-campaign reporting, integrity checks, human review, confidence semantics, sequential transitions, and proof-state isolation. Tests are authored; execution and CI status must be reported separately.
