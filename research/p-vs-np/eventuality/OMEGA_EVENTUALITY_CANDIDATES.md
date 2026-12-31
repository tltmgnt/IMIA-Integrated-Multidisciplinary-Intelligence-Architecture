# IMIA Ω∞ — 200-class eventuality candidate overlay

## Purpose and authority

This is a supplemental candidate taxonomy. It does not replace the canonical `E001–E160` catalog, the existing 140-scenario engineering matrix, or component-local catalogs.

Every candidate starts with `canonical_event_id: UNCLASSIFIED`, `classification_status: UNCLASSIFIED`, `investigation_required: true`, `implementation_status: NOT_IMPLEMENTED`, `execution_status: NOT_RUN`, and empty test/evidence references. This prevents the candidate inventory from inflating canonical coverage.

A candidate may map to an existing canonical event only after documented taxonomy review establishes semantic equivalence. A genuinely distinct event requires approval through the canonical taxonomy's versioned change process. Do not assign mappings by lexical similarity alone.

## Inventory

The machine-readable catalog contains 200 candidates across 20 domains, ten per domain: input/data integrity; data consistency; agent execution; multi-agent coordination; network/external services; authentication/authorization; security/adversarial behavior; concurrency/distributed state; transactions/persistence; state lifecycle; Git/repository engineering; CI/testing; verification/formal methods; epistemic integrity; research/experimentation; resource/performance; recovery/resilience; governance/human oversight; learning/adaptation; and external/catastrophic events.

## Validation

Run:

```bash
python tools/validate_omega_eventuality_candidates.py
python -m unittest tests.test_omega_eventuality_candidates -v
```

The validator checks counts, IDs, domain membership, fail-closed policy, and prohibits unsupported canonical mappings or PASS claims. It validates catalog integrity only; it does not execute handlers or establish coverage.

## Reconciliation protocol

For each candidate, compare trigger, affected state, handler semantics and recovery behavior with canonical `E001–E160`. Record `MATCHES_EXISTING`, `DISTINCT_CANDIDATE`, or `NEEDS_REVIEW` in a reviewed crosswalk. Preserve canonical IDs for genuine matches. Propose new canonical events only where semantic distinctions justify them. Link accepted mappings to taxonomy-review evidence and catalog revision. Independently validate mappings before updating coverage denominators.

## Acceptance boundary

A valid catalog is not a tested handler. A test reference is not a passing test. A passing test is not independent reproduction. No candidate is covered until applicable detection, classification, handling, evidence persistence, recovery and governance dimensions are demonstrated at an exact commit.
