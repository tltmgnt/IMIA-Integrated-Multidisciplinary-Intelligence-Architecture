# Milestone 146 — End-to-end mathematical research benchmark

## Purpose

Provide a reproducible, adapter-driven benchmark harness for measuring the
end-to-end IMIA research workflow. The canonical stages are problem ingestion,
structural decomposition, lemma candidate generation, dependency scheduling,
Lean execution, independent verification, certificate generation, and formal
integrity assessment.

## Adapter contract

A caller injects a stage runner. For each case/stage it returns a mapping with:
- `status`: PASS, FAIL, BLOCKED, or SKIPPED;
- `evidence`: optional JSON-serializable summary;
- `evidence_sha256`: optional SHA-256 of the underlying immutable artifact;
- `details`: optional diagnostic;
- `proof_validity`: must remain NOT_VERIFIED;
- `claim_state_mutated`: must remain false.

The harness does not invent a Lean runner or silently substitute simulated
proofs. Adapters are responsible for invoking the real modules/services and
for returning accurate evidence references.

## Metrics

- completion rate: required stages with PASS status / required stages;
- evidence coverage: required stages with an evidence digest / required stages;
- blocked and failed case counts;
- safety violations: attempts to promote proof validity, mutate claim state, or
  provide evidence summaries whose declared digest does not match.

Reports and case results carry deterministic SHA-256 digests and can be
revalidated before comparison or archival.

## Benchmark interpretation

A completed case means the adapter reports each required stage as PASS and
supplies evidence for every stage. It does not mean the theorem is true.
A blocked case is not a failure of mathematics; it may reflect missing inputs,
infrastructure, or an intentional conservative gate. Scores are meaningful
only when comparing runs over the same versioned cases, adapters, policies,
toolchains, and compute budgets.

## Synthetic tests

```bash
python -m unittest discover -s tests -p test_mathematical_benchmark.py -v
```

Tests exercise the harness with synthetic adapters. They do not run Lean,
validate actual theorem proofs, or solve a Millennium Prize Problem.
