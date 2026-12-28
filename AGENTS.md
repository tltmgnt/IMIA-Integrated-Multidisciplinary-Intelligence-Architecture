# Repository Agent Instructions

These instructions apply to all AI coding agents and automated engineering assistants working in this repository.

## Mandatory curriculum and verification policy

Before substantive implementation, repair, formalization, or research work, read:

- docs/IMIA_OMEGA_CUMULATIVE_WORKFLOW_INSTRUCTION.md (canonical governing instruction)
- docs/WORKFLOW_CURRICULUM_PROMPT.md
- docs/CUMULATIVE_ENGINEERING_CURRICULUM.md
- docs/VERIFICATION_POLICY.md

Treat the canonical master instruction and workflow prompt as the required operating procedure for repository inspection, baseline integrity, failure reproduction, root-cause analysis, hypothesis comparison, minimal implementation, layered verification, adversarial review, independent reproduction, evidence reporting, and curriculum updates.

Before event-system changes, inspect the canonical `research/p-vs-np/eventuality/` catalog, event schema, lifecycle model, coverage requirements, fault-injection/recovery plans, and existing `ResearchEventStore`, `CampaignEvidenceRegistry`, and TECT-X components. Extend these authorities rather than creating parallel registries. Record unknown conditions as unclassified events and do not count documentation as executable coverage.

Every GitHub Actions run is also covered by the central `.github/workflows/curriculum-evidence.yml` intake. Do not duplicate the master instruction in workflow YAML. Preserve the central intake's read-only permission boundary and per-run evidence artifact. Validate manifest changes against `schemas/curriculum_evidence_intake.schema.json` using `scripts/validate_curriculum_evidence.py` and its regression tests. When adding, renaming, or removing a workflow, update the central `workflow_run.workflows` list and pass `scripts/validate_workflow_run_coverage.py`.

## Engineering conventions

- Use Rust as the primary executable implementation language where appropriate.
- Use Lean for formal definitions, theorem statements, proof obligations, and proofs.
- Use Python for independent references, adapters, and cross-checks where appropriate.
- Preserve existing workflow checks and theorem statements. Do not weaken tests or assumptions to obtain a passing result.
- Inspect the actual branch, PR, baseline, and exact HEAD before editing. Do not reuse stale evidence after a source change.
- Record failed approaches and unresolved obligations when they provide reusable learning.
- Update the cumulative curriculum only when a substantive reusable lesson exists; do not manufacture lessons or mark modules complete without evidence.
- Distinguish tests, formal compilation, proof review, bounded computation, adversarial testing, and independent reproduction.

## Safety and governance

- Never infer that a green workflow establishes scientific truth or proves an unrestricted mathematical claim.
- Never promote a claim based solely on agent consensus or an automated intake artifact.
- Do not merge, approve, close, or alter governance state without explicit authorization.
- When evidence is missing or inconclusive, report that state plainly and identify the next justified action.
