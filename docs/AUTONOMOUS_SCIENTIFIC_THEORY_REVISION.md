# IMIA M43 — Autonomous Scientific Theory Revision & Evidence-Driven Model Selection Ω

## Purpose

M43 compares versioned candidate theories against registered evidence and records auditable, evidence-bound revision proposals. It separates descriptive comparison from scientific judgment and proposal from adoption.

## Pipeline

1. Register immutable theory revisions with explicit assumptions and explanatory claim IDs.
2. Register evidence records with source references, provenance, timestamps, and a declared verification status.
3. Record a theory evaluation bound to the exact theory digest and evidence digests. The evaluator supplies a claim-to-coverage mapping, unresolved M42 conflict IDs, limitations, and assessment basis.
4. Compare two or more evaluations. The result reports evidence status, explanatory coverage counts, unresolved conflicts, and limitations. It deliberately returns `NO_AUTOMATIC_WINNER`; it does not rank theories by a generated scalar score.
5. Submit a revision proposal bound to the exact source theory revision, source evaluations, evidence, affected claims, and conflict IDs.
6. Keep the proposal at `PROPOSED_NOT_ADOPTED`. Adoption, claim revalidation, and conflict adjudication remain separate governed workflows.

## Evidence and comparison semantics

- Only records labelled `VERIFIED` count as verified evidence for the descriptive gate.
- Any unverified or disputed evidence is surfaced and blocks that evaluation from the current admissibility list.
- Declared limitations also block admissibility.
- Explanatory coverage is caller-supplied and boolean; this module does not infer whether a theory actually explains an observation.
- Unresolved conflict IDs are carried forward; the engine does not silently clear M42 conflicts.
- Admissibility is not a winner declaration. Multiple, zero, or incomparable candidates may remain.

## Governance invariants

- Theory, evidence, evaluation, proposal, and event records are immutable / append-only.
- Digests bind evaluations and proposals to exact input snapshots.
- A revision proposal does not overwrite the source theory, mutate M41 claim status, or resolve M42 conflicts.
- No automatic theory adoption, claim rejection, evidence revocation, or TECT-X promotion occurs.
- External source authenticity, reviewer identity, evidence verification, and evaluation quality are not independently authenticated by this module.

## API

- `register_theory(theory)`
- `register_evidence(evidence)`
- `record_evaluation(...)`
- `compare_theories(evaluation_ids)`
- `propose_revision(...)`
- `get_proposal(proposal_id)`
- `verify_event_ledger()`

Run focused tests with:

```bash
pytest -q tests/test_autonomous_scientific_theory_revision.py
```

Tests are authored but must execute in repository CI before merge. This milestone does not establish scientific truth or solve any open mathematical problem.
