# IMIA M37 — Autonomous Cross-Campaign Evidence Synthesis & Scientific Discovery Ω

## Objective
Compare independently registered campaign observations to identify exact, explicitly scoped recurring patterns and value disagreements. Produce auditable research hypotheses without asserting mathematical discovery, causality, or theorem verification.

## Input contract
The synthesizer consumes a CampaignEvidenceRegistry. Each campaign must pass M36 validation, including evidence resolution, output digest verification, and reproduction payload checks. Its output must contain an `observations` list. Each observation contains:
- `pattern_id`: stable domain-defined identifier
- `description`: human-readable meaning
- `value`: JSON-compatible observation
- `unit`: declared unit or representation
- `scope`: declared mathematical/computational scope
- `evidence_id`: evidence registered on the same campaign

## Synthesis behavior
1. Exclude campaign records that fail M36 assurance or contain malformed/unlinked observations.
2. Group only exact matches on pattern_id, unit, and scope.
3. Require observations from at least two distinct campaign problem identifiers.
4. Classify identical canonical values as REPEATED_OBSERVATION.
5. Classify different values as VALUE_DISAGREEMENT_REQUIRES_REVIEW, not as a proven contradiction.
6. Generate deterministic, evidence-linked PROPOSED hypotheses for expert review and further testing.
7. Preserve claim registry state; this milestone never promotes or rejects claims.

## Scientific safeguards
- Exact key matching avoids speculative semantic equivalence.
- Same-campaign repeat runs do not count as cross-campaign support.
- Different units or scopes are not compared.
- Value disagreement can reflect differing definitions, assumptions, methods, uncertainty, or scope.
- Hashes provide content-integrity checks, not source authentication.
- Repeated patterns do not establish a theorem, causal relation, or novel mathematical result.
- Every generated hypothesis remains PROPOSED and includes independent reproduction, adversarial testing, and formalization requirements.

## Files
- src/imia/cross_campaign_synthesis.py
- tests/test_cross_campaign_synthesis.py
- docs/M37_CROSS_CAMPAIGN_EVIDENCE_SYNTHESIS.md

## Acceptance criteria
1. All six campaign IDs can participate through M36-validated records.
2. Missing, malformed, or unlinked observation evidence fails closed.
3. Only exact pattern/unit/scope keys are compared.
4. A shared pattern requires at least two distinct campaign IDs.
5. Value disagreement is a review signal, not an automatic contradiction.
6. Hypothesis IDs and results are deterministic for identical inputs.
7. Claim states and proof registry are not mutated.
8. Synthetic integration tests clearly label fixtures as synthetic.
9. No theorem proof, solution, causal discovery, or mathematical discovery is claimed.

## Validation status
Automated tests are authored. Actual pytest and GitHub Actions results must be checked on the PR before CI verification is claimed.
