# M60 — Repository-native cycle assurance integration

## Objective

Connect the existing CampaignEvidenceRegistry and fail-closed
six_campaign_execution_gate.evaluate_cycle to a repeatable command-line
entry point. M60 is an integration adapter, not a new source of evidence.

## Command

After installing the project:

    python -m imia.cycle_assurance \
      --cycle-id CYCLE_ID \
      --registry registry.json \
      --formal-checks formal-checks.json \
      --adversarial-reviews adversarial-reviews.json \
      --independent-reviews independent-reviews.json \
      --output assurance-report.json

The registry input must be a serialized CampaignEvidenceRegistry.to_dict()
object. Each review/check input is a JSON object keyed by campaign run_id.
The adapter writes a deterministic JSON report through a temporary file and
atomic replacement. Exit status is 0 only when the existing gate reports
COMPLETE; it is 2 when blocked.

## Fail-closed behavior

- Missing, malformed, duplicate, or mismatched evidence remains blocked by
  the existing registry/gate validation.
- The adapter never synthesizes a reproduction, formal-check result,
  adversarial review, independent review, operator identity, or checker identity.
- A record supplied in JSON is a declaration. The adapter does not authenticate
  operators, reviewers, environments, checkers, signatures, or external systems.
- A completed cycle means only that declared dossier requirements passed the
  structural gate. It is not a theorem proof, independent mathematical
  validation, or a Millennium Problem solution.
- solution_claim and theorem_verified remain false.

## Validation

Focused tests cover empty-cycle blocking, required mapping types, invalid
registry schema, and rejection of non-object JSON. The repository CI result
must be checked on the pull request before calling this milestone validated.

 
## M61 — Passing formal outcome required

The six-campaign completion gate accepts `PASSED`, `FAILED`, and
`INCONCLUSIVE` as valid recorded formal-check outcomes, but only `PASSED`
can satisfy cycle completion. `FAILED` and `INCONCLUSIVE` remain visible in
the dossier and force the cycle to remain `BLOCKED`. This distinguishes
recording a legitimate negative/inconclusive result from accepting it as
successful assurance. A `PASSED` declaration is still metadata: the gate
does not authenticate the checker or independently validate its artifact.

 
## M62 — Content-addressed assurance artifacts

The cycle gate now requires a canonical JSON artifact payload and matching
SHA-256 digest for each formal-check record, adversarial review, and
independent review. Missing or mismatched artifact content blocks completion.
This provides tamper-evident payload integrity within the submitted record.
It does not authenticate the person or service that supplied the record,
prove that the declared review actually occurred, or validate the mathematical
correctness of a formal-check result. Those require separately verifiable
signatures, trusted identities, and checker execution/provenance.


## M63 — Structured assurance artifact validation

Each formal-check and review artifact must now be a non-empty JSON object,
not merely any JSON scalar or collection. Its digest must be exactly 64
lowercase hexadecimal characters and match the canonical SHA-256 digest of
that object. This prevents null, empty, scalar, and malformed-digest values
from satisfying the artifact-presence check. It remains an integrity/schema
check, not reviewer authentication, proof of execution, or mathematical
validation.
