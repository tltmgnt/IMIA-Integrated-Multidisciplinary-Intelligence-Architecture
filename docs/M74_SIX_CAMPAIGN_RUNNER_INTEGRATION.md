# M74 — Six-Campaign Runner Integration

## Purpose

M74 connects the bounded six-campaign runner to the M73 persistent execution
envelope and hash-chained JSONL ledger. It records one primary execution and
one explicitly classified same-runtime replay per campaign.

## Run

```bash
python -m imia.persistent_cycle
```

Or call `imia.persistent_cycle.run_persistent_cycle(output_dir, source_commit=...)`.
The function writes the usual cycle dossier directory and adds
`execution-ledger.jsonl`. If `source_commit` is omitted, it uses
`GITHUB_SHA` when available and otherwise records `local-unpinned`.

## Failure behavior

If the existing cycle orchestrator raises before returning a report, M74
appends a FAILED cycle-level envelope and re-raises the original exception.
A replay exception is recorded as FAILED and does not disappear from the
ledger. Ledger verification is performed before the report is returned.

## Assurance boundary

The six probes remain finite, domain-themed computational observations. A
same-runtime replay is not independent reproduction. The ledger's hashes
detect accidental or adversarial alteration relative to the retained chain;
they do not authenticate authorship, establish scientific truth, or prove a
Millennium problem. Formal proof and independent reproduction remain NOT_RUN.
