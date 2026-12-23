# M75 — Independent Reproduction Engine Ω

## Purpose

M75 adds a reusable API for reproducing a completed persisted execution with
an alternate implementation or in a distinct declared environment. It passes
the primary execution's exact input object to the supplied callable and
compares successful outputs using canonical JSON equality.

## Independence gates

- `INDEPENDENT_IMPLEMENTATION`: the reproduction must supply a distinct
  `implementation_id`.
- `INDEPENDENT_ENVIRONMENT`: the supplied environment descriptor must differ
  from the primary record's descriptor.

The gate is intentionally conservative but does not prove that implementations
were independently authored, that environments are isolated, or that either
implementation is scientifically correct. A distinct label alone is not
evidence of genuine independence. External attestation and review remain
separate assurance requirements.

## Failure handling

A reproduction exception is recorded as a FAILED envelope with its error
metadata. It is not converted into a mismatch or discarded. Every reproduction
is linked to the primary run through `replay_of`, and the ledger is verified
after append.

## Output semantics

- `matches_primary=true`: canonical JSON outputs are equal.
- `matches_primary=false`: outputs differ; inspect the two outputs and their
  evidence before drawing scientific conclusions.
- `matches_primary=null`: reproduction execution failed and comparison was
  not possible.

No reproduction result, by itself, establishes a theorem or scientific claim.
