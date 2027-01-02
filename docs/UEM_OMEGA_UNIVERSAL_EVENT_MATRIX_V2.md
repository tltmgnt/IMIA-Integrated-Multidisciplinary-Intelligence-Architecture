# UEM-Ω Universal Event Matrix v2

## Purpose and compatibility

This additive, open-world taxonomy provides a shared vocabulary for 30 discovery
domains, 10 event classes, 20 event behaviors and 16 intelligence-engine roles.
It integrates with TGA-Ω through a five-dimension event-class crosswalk.

It does not replace the existing 30-domain/25-failure operational execution
matrix, the 100-domain overlay, the UEE 140-scenario matrix, or canonical
E001-E160 event catalog. It does not allocate canonical event IDs and does not
claim exhaustive coverage of future events.

## Taxonomy dimensions

- Domains D01-D30: where an event may occur.
- Classes C01-C10: what kind of change or event is involved.
- Behaviors B01-B20: how an event manifests or evolves.
- Engines E01-E16: specialized analysis responsibilities.
- TGA crosswalk: maps event classes into Gs, Gc, Gd, Gk and Ge diagnostic views.

The Cartesian product is a compositional search space, not a finite list of
every possible event. Candidate enumeration must preserve explicit budgets and
unexplored remainders using the existing scenario engine.

## Observation and lifecycle semantics

PREDICTED, HYPOTHESIZED, OBSERVED and UNKNOWN are distinct observation states.
A prediction is not an observation. Taxonomy membership is not evidence.

Lifecycle transitions are constrained by `src/imia/uem_universal_matrix.py`.
VALIDATED, CONFIRMED, VERIFIED and CLOSED require evidence references.
CLOSED additionally requires independent verification. UNKNOWN requires a
reason and must preserve the raw observation. Candidate IDs remain outside
the canonical E### namespace.

## Validation

```bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_uem_universal_matrix.py' -v
```

The tests validate taxonomy cardinalities, crosswalk integrity, event-record
requirements, prediction/observation separation, unknown-event handling,
closure evidence and lifecycle transitions. They do not establish live event
coverage or the truth of referenced evidence.
