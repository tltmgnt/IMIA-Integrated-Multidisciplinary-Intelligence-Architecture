# TECT-X N1–N7 novelty claim catalog

**Status:** versioned hypothesis catalog; all seven claims load as `DRAFT`. No novelty claim is accepted by this catalog.

## Purpose and dependency

This increment supplies stable source records for the seven hypotheses specified in the IMIA novelty dossier. It is stacked on the TECT-X novelty registry implementation in PR #1258 and is intended to merge only after that dependency is accepted. The dossier in PR #1257 remains a separate pending documentation change.

The catalog is implemented in `src/imia/novelty_claims.py`. Calling `register_novelty_hypotheses(registry, owner=...)` creates seven DRAFT entries in `NoveltyRegistry`. It does not add evidence, preregister protocols, assert that components are complete, or advance any lifecycle state.

## Stable claim catalog

| ID | Hypothesis | Prior-art references | Evaluation obligations |
|---|---|---|---|
| N1 | Unified epistemic governance across workflows | PA-03, PA-05, PA-08, PA-09 | Adversarial transitions; stale-revision and cross-workstream tests; independent audit; comparison with two governance baselines |
| N2 | Target-relative gap analysis as research navigation | PA-04, PA-07, PA-09 | Blinded expert benchmark; inter-rater agreement; precision/recall; downstream task utility |
| N3 | Open research frontier with bounded execution | PA-01, PA-02, PA-07, PA-08 | Equal-budget comparisons; validated findings per resource; safe-stop/recovery tests; planned-versus-actual records |
| N4 | Research-to-evidence continuity and dependency revalidation | PA-04, PA-05, PA-06, PA-09 | Blind audit/reconstruction; mutation tests; dependency-change challenges; independent replay |
| N5 | Formal and empirical assurance without evidence conflation | PA-01, PA-06, PA-08 | Typed cross-modal fixtures; adversarial conflation tests; formal-statement review; separate acceptance criteria |
| N6 | Cross-disciplinary structural transfer with receiving-domain validation | PA-07, PA-09 | Blinded held-out domain pairs; negative controls; expert adjudication; false-transfer reporting; receiving-domain prediction |
| N7 | Shared assurance contracts for scientific and engineering agents | PA-03, PA-05, PA-08 | Cross-domain adversarial suite; exact-head stale-evidence tests; action/permission audit; independent reproduction; unsupported-action rate |

The PA identifiers correspond to the starter prior-art registry in the novelty dossier. That registry is explicitly non-exhaustive; these references are discovery links, not a completed systematic literature review.

## Registration semantics

- IDs N1–N7 are stable identifiers; do not reuse an ID for a materially changed claim.
- The catalog preserves the hypothesis statement, prior-art boundary, falsifiers, component labels, prior-art IDs, and evaluation-obligation labels.
- `register_novelty_hypotheses` creates only DRAFT claims. Evidence and lifecycle transitions must be added through the separate registry API.
- A duplicate ID fails closed. Registration does not overwrite an existing claim.
- Component labels are traceability targets, not assertions that every referenced capability is implemented, complete, or validated at the current repository head.
- Evaluation-obligation labels are planning metadata. They do not replace protocol preregistration, actual evidence artifacts, or the registry's transition gates.

## Validation boundary

Tests verify that all seven stable IDs are present, metadata is non-empty, duplicate registration is rejected, and loading the catalog creates no evidence and performs no state transitions.

Passing these tests establishes only catalog and registration behavior. It does not establish implementation coverage, prior-art completeness, comparative performance, independent reproduction, human acceptance, or scientific novelty.

## Next evidence work

1. Resolve each component label to exact repository paths and commits.
2. Convert each evaluation obligation into a versioned protocol with datasets, baselines, metrics, thresholds, budgets, and analysis plans.
3. Obtain independent panel approval before preregistration and held-out evaluation.
4. Attach evidence references to the matching claim and exact implementation revision.
5. Preserve narrowed, rejected, and inconclusive outcomes as first-class results.
