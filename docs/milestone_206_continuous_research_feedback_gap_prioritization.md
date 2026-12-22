# IMIA Milestone 206 — Continuous Research Feedback and Topological Gap Prioritization

## Objective

Connect unresolved research obligations to a repeatable prioritization and evidence-feedback loop. The engine ranks declared gaps, recommends the next bounded research action, and records whether evidence is proposed, collected, independently verified, rejected, or inconclusive.

## Priority model

For each gap, inputs are normalized to [0, 1]:

- severity: mathematical impact of the unresolved obligation;
- dependency centrality: downstream obligations affected;
- uncertainty: uncertainty about the gap or proposed resolution;
- tractability: estimated ability to make progress;
- evidence deficit: lack of adequate supporting evidence;
- estimated effort: normalized expected effort.

The score is:

`P(g) = (0.30S + 0.20D + 0.20U + 0.20T + 0.10E)/(0.25+C)`

where C is estimated effort. The score is a prioritization heuristic, not a probability of proof success. Inputs are supplied by the research workflow and should be justified in the dossier.

## Feedback states

- OPEN / IN_PROGRESS: no qualifying new evidence.
- EVIDENCE_PENDING: evidence exists but independent verification is outstanding.
- READY_FOR_REVIEW: at least one evidence item is independently verified; external review remains mandatory.
- BLOCKED: rejected evidence or invalid closure conditions require revision.
- CLOSED_BY_EXTERNAL_AUTHORITY: a closure authorization digest is supplied, an injected external authorization verifier authenticates it, and independently verified evidence exists.

The module never closes a mathematical obligation solely because evidence was submitted or a score is high. External closure authorization is not trusted by digest presence alone; the caller must provide an authorization-verifier callback. Missing or failing verification keeps the gap BLOCKED.

## Research actions

Gap categories map to bounded next steps: formal statement freeze, semantic review, proof-obligation decomposition, dependency/axiom audit, assumption testing, reproducible computation, independent replay, provenance validation, and adversarial challenge.

## Portfolio behavior

Six problem reports are emitted in canonical order. Missing gap inputs yield empty gap lists and therefore do not imply research completion. All proof-state invariants remain `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

## Tests

Twenty-five synthetic tests cover scoring, stable ranking, validation, feedback transitions, external closure gating, cross-problem isolation, portfolio ordering, and proof-state invariants. They are authored but not represented as executed or passing.
