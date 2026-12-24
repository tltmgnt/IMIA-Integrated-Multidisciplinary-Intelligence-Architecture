# LeCun World Model Challenge (WMC)

## Purpose and attribution

This benchmark translates Yann LeCun's published arguments about abstract predictive representations, action-conditioned world models, and objective-driven planning into falsifiable engineering questions. It is inspired by those arguments, not endorsed by LeCun and does not claim IMIA implements JEPA.

References:
- LeCun et al., *World models: Enabling the next AI revolution* (2026), https://doi.org/10.1002/aaai.70110
- *Learning Abstractions: A Conversation with Yann LeCun*, Daedalus / American Academy of Arts & Sciences, https://www.amacad.org/publication/daedalus/learning-abstractions-conversation-yann-lecun
- Meta AI, *Yann LeCun on a vision to make AI systems learn and reason like animals and humans*, https://ai.meta.com/blog/yann-lecun-advances-in-ai-research/

## Architecture contract

A world-model experiment distinguishes observation at t, action/intervention, predicted task-relevant next-state representation, observed next state, metric evaluation, and separately governed decision to plan, act, or abstain.

Conceptual transition:
- z_t = encoder(o_t)
- z_hat_(t+1) = predictor(z_t, a_t, context_t)
- z_(t+1) = encoder(o_(t+1))
- error_t = metric(z_hat_(t+1), z_(t+1))

The trainable linear reference baseline is implemented in [docs/JEPA_INSPIRED_WORLD_MODEL.md](JEPA_INSPIRED_WORLD_MODEL.md). It uses an online encoder, EMA target encoder, and action-conditioned predictor. It remains an educational linear model, not LeCun's JEPA implementation. The numeric trial evaluator remains a separate measurement component.

## Six campaigns

| ID | Research question | Minimum evaluation |
|---|---|---|
| WMC-01 | Does the representation preserve task-relevant state? | State prediction on frozen validation/test splits; feature coverage and tolerances |
| WMC-02 | Does prediction depend meaningfully on the proposed action? | Action-conditioned predictions vs observed outcomes and action-ablated baselines |
| WMC-03 | Are causal claims supported by intervention design? | Randomized or justified quasi-experimental design, assumptions, negative controls and sensitivity analysis |
| WMC-04 | Does planning improve long-horizon goal attainment? | Preregistered objectives, constraints, horizon, baseline policies, cumulative cost and safety violations |
| WMC-05 | Does adaptation improve without unacceptable forgetting? | Frozen prior-task suite, new-task adaptation, retention and interference measurements |
| WMC-06 | Can the system conduct reproducible scientific discovery? | Competing hypotheses, discriminating experiments, preregistered predictions, held-out observations, independent reproduction |

Campaign labels do not mean a campaign is complete merely because code executes.

## Required trial record

Preserve unique trial/campaign/model IDs and immutable versions; dataset ID/digest/split/provenance; observation, action, prediction and outcome; units and feature semantics; missingness policy; metric/tolerance/weights; random seeds and environment versions; failures, exclusions, counterexamples and protocol deviations.

No training examples may leak into held-out test or OOD evaluation. Freeze dataset partitions before model comparison. Report all attempted trials and exclusions.

## Executable scope

The module src/imia/world_model_challenge.py provides exact feature-set validation for numeric maps, per-feature absolute error, MAE and weighted MAE, explicit tolerances/weights, held-out split enforcement, and descriptive campaign aggregation.

It does not implement representation learning, JEPA, perception, physical simulation, causal identification, planning, continual learning, or autonomous discovery. WMC-03 through WMC-06 are protocol specifications, not completed capabilities.

## Acceptance and evidence

Publish frozen protocol and preregistration digest; model and dataset digests; baseline and ablation results; per-trial predictions/outcomes; failed trials/exclusions/adverse findings; calibration and uncertainty analysis where probabilistic forecasts are made; independent reproduction details and reviewer identity; domain limitations and safe-use boundary.

A tolerance pass means only that supplied numeric features met declared tolerances. It does not prove causality, physical understanding, general intelligence, scientific truth, or permission to act. Statistical claims require appropriate sampling, uncertainty estimates and analysis beyond the descriptive evaluator.

## Reproduction

Run pytest tests/test_world_model_challenge.py, then the complete repository test suite and lint before merge. Attach benchmark results as CI artifacts. Do not mark a campaign validated from unit tests alone.
