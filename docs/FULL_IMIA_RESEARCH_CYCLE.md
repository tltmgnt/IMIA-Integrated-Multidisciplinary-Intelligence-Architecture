# Full IMIA Research Cycle Orchestrator

## One-dispatch execution

The **Full IMIA research cycle** GitHub Actions workflow connects the existing
six-track IMIA research-cycle implementation to the W27.44 pinned external
source-replay harness. It is a single manually dispatched job, runs the
phases in sequence, and retains one combined artifact.

1. Run the existing six-track IMIA cycle, including its finite domain-specific
   model experiments, same-runtime repeat checks, and cross-problem hypothesis
   record.
2. Optionally run the ResearchOS assurance adapter on the six dossiers.
3. Check out each selected external repository at the immutable SHA in
   `research/external-replay/manifest.v1.json`.
4. Execute that campaign's declared commands, preserving command logs,
   durations, exit codes, and SHA-256 digests. A failed campaign does not
   prevent the remaining campaigns from being attempted.
5. Write a combined `results.json`, the six-track dossiers, external replay
   results, and per-campaign logs.

Open **Actions → Full IMIA research cycle → Run workflow**. Use `all` to run
all six external replay campaigns. A comma-separated selection is also
supported: `P1-RH,P1-NS,P1-YM,P1-HODGE,P1-BSD,P1-PNP`.

The default per-command timeout is six hours and the default Git operation
timeout is 30 minutes. The workflow job has a six-hour overall limit. If a
campaign needs longer, increase the per-command timeout only if the GitHub
Actions job limit and available runner capacity permit it.

## Output structure

- `results.json`: top-level run status, phase statuses, digests, cross-campaign
  proposal, and explicit assurance boundary.
- `imia-cycle/<run-id>/results.json`: six-track IMIA research report.
- `imia-cycle/<run-id>/<problem-id>.json`: per-problem dossiers.
- `external-replay/results.json`: aggregate external replay status.
- `external-replay/<campaign-id>.result.json`: per-campaign replay record.
- `external-replay/<campaign-id>/source/`: pinned checkout.
- `external-replay/<campaign-id>/logs/`: stdout and stderr evidence.

Download the single artifact named `imia-full-research-cycle-...` from the
completed Actions run. The artifact is retained for 90 days.

## What this cycle does and does not establish

This implementation orchestrates the research and verification components
that already exist in IMIA. It does **not** yet provide an autonomous theorem
prover, open-ended agentic mathematical discovery, or automatic recursive
research-loop execution. The built-in six-track phase currently performs
bounded domain-faithful experiments and explicitly scoped smoke probes; the
cross-problem output is a proposed engineering hypothesis, not a mathematical
reduction or discovery.

The external replay phase verifies that documented commands execute at pinned
source commits. It does not establish that the external artifacts prove the
unrestricted Millennium problems. The Hodge, BSD, and VP/VNP campaign scope
qualifications remain those in the external replay manifest.

The combined report hard-codes no solved claims and records zero accepted
independent reproductions, formal proofs, or expert reviews. A green workflow
means the declared software and source-replay steps completed; it is not
mathematical proof acceptance. The workflow never changes TECT-X claim state,
creates independent-reproduction receipts, or automatically dispatches the
next cycle.

## Security and operations

- GitHub Actions token permissions are read-only for repository contents.
- External checkouts are detached at exact commit pins and the runner verifies
  the checked-out SHA.
- Commands run on a hosted GitHub Actions runner, not in a hardened sandbox.
  In particular, upstream Yang–Mills verification documents a portable
  fake-landrun limitation; do not treat it as Linux/Landrun isolation.
- Review upstream scripts and dependencies before execution. A pinned commit
  improves reproducibility but does not make its code safe.
- Use a fresh output directory for every run. The orchestrator refuses to
  overwrite a non-empty output directory.
