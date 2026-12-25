# Executable six-campaign provenance audit

## Run

From the repository root:

```bash
python -m pip install -e .
python scripts/audit_paper1_campaigns.py
```

Outputs:

- `artifacts/paper1-provenance-audit/audit.json`
- `artifacts/paper1-provenance-audit/audit.md`
- `artifacts/paper1-provenance-audit/dossiers/{problem-id}.json` (six individual dossiers)

Use `--root` and `--output-dir` to audit another checkout or destination.

## What it joins

The audit reads the existing Clay source register and official-PDF ingestion manifest, six research workspace JSON files, the statement review registry, the candidate ledger, the finite Millennium replay report, problem-keyed formalization artifacts, and optional independent-reproduction receipts. It reuses `build_millennium_audit_report`, `build_millennium_review_registry`, and `verify_stored_artifact`; it does not fork their logic.

The audit binds a candidate to a problem only when the ledger contains an unambiguous explicit `problem_id` or candidate identifier. It binds a replay only when the replay report contains the exact candidate ID. Generic Lean source files are not attributed to an individual problem merely because they exist.

## Current behavior and boundaries

- Missing workspaces remain `NOT_INITIALIZED`; the audit never creates synthetic researcher workspaces.
- Missing source PDFs, candidate records, replay rows, or reproduction receipts remain explicit blockers.
- Official PDF hashes are rechecked against the existing content-addressed store.
- A replay match is evidence only for the registered finite predicate and recorded inputs.
- A declared reproduction receipt remains unverified until an independent reviewer validates the separate environment and execution.
- The audit is read-only with respect to research workspaces, candidate ledgers, replay records, and proof registries. It writes only the audit output directory.
- It never changes claim state and always sets `solution_claim=false`, `proof_complete=false`, and `millennium_problem_resolution=NOT_ASSESSED`.

## Workflow integration

The existing `.github/workflows/millennium-replay.yml` builds official-source, formalization, candidate, and replay artifacts. Run this audit immediately after `scripts/build_millennium_replay.py` in that workflow to emit the six dossiers from the same CI checkout and upload them as a separate audit artifact.

The audit does not independently reproduce mathematical results. Independent reproduction requires a separately provisioned run and review receipt; a second invocation of this audit is not reproduction.
