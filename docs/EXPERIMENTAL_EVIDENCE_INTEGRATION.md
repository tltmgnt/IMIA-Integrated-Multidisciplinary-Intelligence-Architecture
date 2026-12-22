# IMIA Milestone 22 — Experimental Execution & Evidence Integration Ω

## Purpose
Connect a reviewed Milestone 21 design to the existing reproduction and evidence registries without bypassing governance.

## Execution gate
`ExperimentalEvidenceIntegration.execute_approved` requires:
- A valid Milestone 21 design report and a selected experiment present in that report.
- An application-level approval record with ACCEPTED status, matching experiment ID, reviewer, and receipt ID.
- A reproduction manifest whose experiment ID matches the selected experiment and whose claim ID is in the design report.
- A deployment-provided runner and executor ID.
- Per-hypothesis evidence profiles and a preregistered interpretation map for REPRODUCED, FAILED, and INCONCLUSIVE outcomes.

## Lifecycle
1. Validate design, approval, manifest, evidence profiles, and outcome mappings.
2. Execute through the existing ReproductionEngine.
3. Bind evidence records to the reproduction record hash and output digest.
4. Register explicit SUPPORTS / CONTRADICTS / INCONCLUSIVE outcomes with EvidenceWeightedRevalidation.
5. Generate evidence assessments for each hypothesis.
6. Persist an integration report linking design, approval, reproduction, evidence, and assessment identifiers.

## Important interpretation
REPRODUCED means the observed output digest matched the manifest's expected output digest. FAILED means it did not. INCONCLUSIVE means no comparison was possible or execution could not produce a comparable result. These are reproduction-engine dispositions, not scientific conclusions.

The outcome-to-hypothesis mapping is explicitly supplied by the caller and should be preregistered during protocol review. This engine does not infer which hypothesis is supported from raw output.

## Governance boundary
The approval receipt is an application-level gate; this module does not authenticate reviewer identity or cryptographically verify the receipt. Evidence assessments do not transition claims. No TemporalRegistry or KnowledgeStateEngine mutation is performed. A separate authorized governance workflow must decide any claim-state transition.

## Audit
The integration ledger is append-only at the SQLite trigger level and SHA-256 hash chained. It links to the reproduction and evidence registries but does not create a distributed transaction across their independent databases. Partial failures can therefore leave a reproduction run or evidence records without a completed integration record; operators must reconcile by IDs.

## Limitations
The runner must be isolated, resource-limited, and independently attested by deployment infrastructure. The code/data/environment digests in the manifest do not prove the runner actually used those artifacts. Evidence quality and independence are caller-supplied metadata, not calibrated probabilities. A successful digest match is not independent replication, causal identification, or scientific truth.
