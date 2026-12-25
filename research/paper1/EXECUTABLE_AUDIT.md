# Executable six-campaign provenance audit

## Run

From the repository root:

```bash
python -m pip install -e .
python scripts/audit_paper1_campaigns.py --strict-integrity
```

Outputs:

- `artifacts/paper1-provenance-audit/audit.json`
- `artifacts/paper1-provenance-audit/audit.md`
- `artifacts/paper1-provenance-audit/dossiers/{problem-id}.json` (six individual dossiers)

Use `--root` and `--output-dir` to audit another checkout or destination.

## What it joins

The audit reads the existing Clay source register and official-PDF ingestion manifest, six research workspace JSON files, the statement review registry, and the repository-native pipeline outputs: per-problem PDF text extractions, review tasks, obligation registry, formalization drafts, strategy graphs, lemma-ledger summaries, candidate ledger, and finite replay report. It also checks optional problem-keyed independent-reproduction receipts. It reuses `build_millennium_audit_report`, `build_millennium_review_registry`, and `verify_stored_artifact`; it does not fork their logic.

The audit binds candidate rows to a problem by explicit `problem_id` or candidate identifier, and accepts multiple candidate rows per problem. Replay result rows are joined only by exact candidate ID. It verifies the digest links already emitted by the extraction → review-task → obligation → formalization-draft → strategy-graph → lemma-ledger/candidate pipeline. Candidate-to-replay linkage is reported separately because the current finite replay report does not carry a digest of the candidate ledger. Generic Lean source files are not attributed to an individual problem merely because they exist.

## Current behavior and boundaries

- Missing workspaces remain `NOT_INITIALIZED`; the audit never creates synthetic researcher workspaces. Shared pipeline artifacts can still be linked to the six problem IDs without pretending that per-problem workspaces exist.
- Missing source PDFs, candidate records, replay rows, or reproduction receipts remain explicit blockers.
- Official PDF hashes are rechecked against the existing content-addressed store.
- A replay match is evidence only for the registered finite predicate and recorded inputs. The default replay workflow may list candidate IDs as unchecked; that is not a replay pass.
- A declared reproduction receipt remains unverified until an independent reviewer validates the separate environment and execution.
- The audit is read-only with respect to research workspaces, candidate ledgers, replay records, and proof registries. It writes only the audit output directory. `--strict-integrity` makes CI fail on a missing or mismatched declared digest edge or invalid source/review/campaign registry; it does not fail merely because research workspaces, mathematical candidates, replay manifests, or independent reproductions have not yet been created.
- It never changes claim state and always sets `solution_claim=false`, `proof_complete=false`, and `millennium_problem_resolution=NOT_ASSESSED`.

## Workflow integration

The existing `.github/workflows/millennium-replay.yml` builds official-source extraction, review tasks, obligations, formalization drafts, strategy graphs, lemma ledger, candidate, and replay artifacts. It now runs this audit immediately after `scripts/build_millennium_replay.py` and uploads `paper1-six-campaign-provenance-audit` separately from the replay report.

The audit does not independently reproduce mathematical results. Independent reproduction requires a separately provisioned run and review receipt; a second invocation of this audit is not reproduction.


## Unrestricted mathematical evidence policy

The six campaigns use unrestricted mathematical arguments as their primary evidence mode. Finite, bounded, sampled, or numerical runs are optional diagnostic artifacts only. They are not required for campaign progress, cannot satisfy proof obligations by themselves, and are not an acceptance gate.

Each campaign has a dedicated evidence register at `research/paper1/evidence/{problem-id}.json`. Registers begin empty and explicitly mark the official target statement as not frozen. Populate them only after preserving the actual argument artifact and its SHA-256 digest. Accepted argument types are:

- `GENERAL_THEOREM_ARGUMENT`
- `EQUIVALENT_FORMULATION`
- `STRUCTURAL_REDUCTION`
- `CONDITIONAL_RESULT`
- `COUNTEREXAMPLE_ANALYSIS`
- `FORMAL_PROOF`
- `UNRESOLVED_PROOF_OBLIGATION`

Every argument must be tied to explicit proof obligations. The audit rejects unsupported argument types, mismatched campaign identities, missing artifact digests, and malformed obligation records. It does not decide whether an argument is mathematically correct.

## Independent proof reproduction

A separate receipt belongs at `research/paper1/reproductions/{problem-id}.json`. The receipt schema is `imia.paper1.independent-proof-reproduction.v1`. It requires a distinct reproducer and operator, an independently described implementation, the source-argument digest, a retained reproduction artifact and digest, comparison method, conflict declaration, and review decision. Same-code replay is not independent reproduction. The audit validates record completeness and declared separation; external identity, organizational independence, and mathematical correctness still require human verification.

## Campaign acceptance

A campaign is no longer blocked merely because no finite replay exists or a finite replay disagrees. It is blocked by missing general mathematical arguments, unresolved proof obligations, absent independent proof reproduction, or the existing source/workspace/provenance requirements. No evidence record automatically promotes a mathematical claim or marks a Millennium problem solved.


### Argument and obligation linkage

Each substantive argument record must have a unique `argument_id`, an allowed `argument_type`, a repository-relative `artifact_path`, and the SHA-256 of the actual retained bytes. The audit verifies that the file exists inside the checkout and that its digest matches. A proof obligation may be marked `DISCHARGED` only when its `argument_refs` identify submitted argument IDs. A `NOT_APPLICABLE_WITH_JUSTIFICATION` obligation must include a written justification. Merely registering an unresolved obligation does not count as a submitted general argument.
