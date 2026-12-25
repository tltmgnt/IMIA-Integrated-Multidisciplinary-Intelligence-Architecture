# IMIA Research Paper 1.0 — validation package

This directory is the repository-native evidence package for the architecture paper. It is deliberately separate from the six mathematical research workspaces.

## Current status

**No six-campaign result is publication-verified by this package.** All six entries in [campaigns.json](campaigns.json) are initialized as `BLOCKED_MISSING_PROVENANCE`. Do not replace that state with a success label until the required artifacts have been retained and checked.

## Package contents

- [VALIDATION_PROTOCOL.md](VALIDATION_PROTOCOL.md): source-to-output chain, execution and reproduction requirements, baseline comparison, and fidelity-gate experiment.
- [campaign.schema.json](campaign.schema.json): machine-readable contract for each campaign dossier.
- [campaigns.json](campaigns.json): six campaign records with problem-specific scope and explicit evidence gaps.
- [RELATED_WORK.md](RELATED_WORK.md): comparison with established provenance, workflow, packaging, and formal-verification systems.
- [evaluation_plan.json](evaluation_plan.json): preregistration template for architecture-level evaluation.

## Existing repository controls to reuse

Do not create parallel provenance systems when existing IMIA controls already cover the requirement:

- `imia.w26_11_benchmark_release`: frozen benchmark release and byte-level artifact verification.
- `imia.w26_13_independent_benchmark_review`: release-bound review attestations and independent reproduction receipts.
- `imia.experiment`: deterministic replay for the supported bounded integer workflow.
- `imia.experiment_custody` and the W26.7 protocol: preregistration and custody contracts.
- Millennium source register, official-statement audit, proof registry, and replay facilities: problem-specific source and proof-obligation records.

These controls have documented boundaries. Hashes do not authenticate sources or people; declarations do not prove execution; replay does not prove scientific validity; and Lean checks do not establish that a formal statement faithfully captures the intended theorem.

## Validation

The schema and JSON files are data contracts, not evidence that any campaign has run. Before publication, validate the JSON against the schema, fill records only from retained repository-native artifacts, run the exact pinned commands, and obtain an independently provisioned reproduction. The validation protocol defines the release gates.

## Publication rule

Report only measured outcomes with denominators, raw artifacts, protocol versions, source revisions, and uncertainty. If an execution or reproduction has not occurred, report it as pending or blocked. Never convert missing evidence into a zero-error result.


## Open-ended six-campaign discovery policy

The governing policy for the 2026-12-25 cycle is [OPEN_ENDED_MATHEMATICAL_RESEARCH_POLICY_V2.md](../../docs/OPEN_ENDED_MATHEMATICAL_RESEARCH_POLICY_V2.md). The cycle request is [2026-12-25-open-ended-six-campaign-cycle.json](../cycle_requests/2026-12-25-open-ended-six-campaign-cycle.json). This registration does not alter the six campaign claim states or assert that unrestricted research has completed. The existing replay and packet-audit workflows are expected to validate source ingestion, dossier integrity, and repository evidence on the PR head; these checks do not prove the six target theorems.
