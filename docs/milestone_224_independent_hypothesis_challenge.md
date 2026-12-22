# IMIA Milestone 224 — Independent Mathematical Hypothesis Challenge Engine

## Objective
Introduce an explicit adversarial challenge gate for hypotheses accepted for testing by Milestone 222. Each challenge dossier must state a formal claim, definitions/domain, assumptions, prior-result references, adversarial constructions, boundary cases, a challenge protocol, an independent reviewer reference, and an independence-attestation reference.

## Outcomes
- `SURVIVES_CHALLENGE`: the recorded challenge protocol did not refute the candidate. This is not proof.
- `COUNTEREXAMPLE_FOUND`: preserve explicit counterexample references; revise or withdraw scope.
- `ASSUMPTION_FAILURE`: preserve failure references and revisit assumptions.
- `INCONCLUSIVE`: challenge evidence is nondiscriminating.
- `BLOCKED`: required material or reviewer conditions are missing.

## Block/unblock discipline
Missing formal definitions, prior-result comparison, adversarial constructions, boundary cases, protocol, reviewer reference, independence attestation, or outcome evidence produces explicit blockers and remediation tasks. A caller must submit a new complete dossier and evidence references to clear the blocker; the engine does not infer completion from a note or an LLM response.

## Data integrity and trust boundaries
Inputs are caller-supplied. References are identifiers, not authenticated evidence, reviewer identity, or proof of organizational independence. The engine checks presence and structural consistency only. It does not search all literature, execute counterexample searches, validate mathematics, or authenticate attestations.

## Six-campaign scope
The portfolio reports challenged, blocked, and missing accepted hypotheses by ID. Campaign identity is inherited from the validated source discovery portfolio; no campaign is silently treated as having passed when no challenge dossier is supplied.

## Proof-state invariant
A surviving challenge is a research triage result, not a theorem proof or acceptance. `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false` remain invariant.

## Tests
Eleven synthetic tests are authored for gate behavior, blocker/remediation handling, counterexample preservation, eligibility, duplicate rejection, missing dossiers, source linkage, and digest integrity. Test execution is not claimed by this PR.
