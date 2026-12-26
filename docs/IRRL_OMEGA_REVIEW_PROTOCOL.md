# IRRL-Ω Independent Review Protocol

## Reviewer workflow

1. Receive an invitation naming the campaign, scope, dossier revision, and expected effort.
2. Register a stable reviewer ID and relevant expertise; public IDs may be pseudonyms.
3. Declare conflicts before assignment. A declared conflict disqualifies the reviewer;
   no declaration blocks assignment.
4. Confirm access to the exact dossier revision and verify artifact digests.
5. Inspect source artifacts independently rather than relying only on campaign summaries.
6. Record commands, tool versions, environment, inputs, outputs, logs, and failures.
7. Submit findings with evidence references, severity, reasoning, and disposition.
8. Undergo independent audit of report completeness and provenance.
9. Participate in governance review. Acceptance of the report does not accept the claim.

## Required report contents

- Review/report IDs, reviewer ID, expertise record, dossier revision and digest.
- Explicit scope and excluded questions.
- Findings with evidence references and severity.
- Separate build, experiment, and mathematical-assessment outcomes.
- Unresolved objections, failed reproductions, and limitations.
- Conclusion limited to the reviewed artifacts and scope.

## Independence controls

A reviewer must not be an author of the dossier. Conflicts must be declared before
assignment, including relevant collaboration, financial interests, institutional,
supervisory, and prior campaign relationships. High-impact conclusions should receive
at least two independently prepared reviews before reviewers compare analyses.
Identity verification is explicitly labeled and is not inferred from affiliation.

## Quality controls

- Findings without evidence references are rejected.
- Reports against stale dossier revisions are rejected.
- Build and experiment reproduction remain separate.
- Experiment replay cannot mark mathematical review completed.
- A successful build cannot establish theorem validity.
- A review report cannot change a proof-registry claim state.
- Revisions link to prior reports; original submissions remain preserved.

## Riemann Hypothesis review checklist

- Exact target statement, domain, and quantifiers.
- Exact Lean declarations, definitions, imports, and theorem dependencies.
- Axiom report and admitted placeholders in the relevant dependency closure.
- Proof-obligation status and relationship to the intended RH statement.
- Analytic argument inspection independent of Lean compilation.
- Numerical precision, truncation, conditioning, error estimates, and finite-scope limits.
- Replay environment, inputs, output digests, and execution logs.
- Explicit account of what has not been proved, reproduced, or independently reviewed.

## Invitation to independent researchers

We invite mathematicians, analytic number theorists, formal-methods specialists, AI
researchers, computational scientists, and university research groups to independently
inspect and evaluate the Riemann Hypothesis research campaign.

Reviewers may examine the Lean formalization and theorem declarations; axiom and dependency
reports; computational experiments and numerical methodology; external replay and
reproducibility; and the distinction between computational evidence and formal conclusions.

We welcome objections, counterexamples, failed reproductions, alternative proof strategies,
and identification of missing assumptions. Participation does not imply endorsement.
Conclusions must be limited to the exact artifacts and revision reviewed.
