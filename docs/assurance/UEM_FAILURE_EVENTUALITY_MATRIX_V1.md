# UEM-Ω Failure Eventuality Matrix v1

## Purpose

This additive matrix defines 25 reusable failure classes and controlled search/assurance vocabularies for the existing UEM-Ω discovery extension. It complements, and does not replace, the existing 30-domain extension, 100-domain overlay, 140-scenario operational matrix, E001-E160 catalog, or review-gated crosswalk.

## Authority boundaries

- This is a non-authoritative discovery taxonomy, not runtime coverage evidence.
- F01-F25 are taxonomy identifiers, not canonical event IDs.
- Existing canonical event and operational scenario identifiers remain immutable.
- Taxonomy membership never approves a semantic crosswalk or advances lifecycle coverage.
- UNEXPLORED, UNRESOLVED, and REOPENED remain visible; they cannot be silently treated as successful search.
- VERIFIED_WITHIN_SCOPE is a status label only. A separate evidence and governance process must establish whether it is justified.

## Failure classes

| ID | Class | Meaning |
|---|---|---|
| F01 | MISSING | A required component, value, event, dependency, or record is absent. |
| F02 | INCORRECT | An existing component or result violates its declared requirement. |
| F03 | INCOMPLETE | Only part of a required operation, artifact, or obligation is satisfied. |
| F04 | CONTRADICTORY | Two or more claims, states, records, or constraints conflict. |
| F05 | INCOMPATIBLE | Components, versions, schemas, or protocols cannot interoperate. |
| F06 | UNAVAILABLE | A required resource or service cannot be accessed when needed. |
| F07 | CORRUPTED | Data, state, artifacts, or evidence have lost integrity. |
| F08 | DUPLICATED | An event, record, or side effect is repeated when uniqueness is required. |
| F09 | UNREACHABLE | A required state, resource, or dependency cannot be reached. |
| F10 | UNBOUNDED | Search, recursion, resource use, or execution lacks an effective declared bound. |
| F11 | NONDETERMINISTIC | Equivalent declared conditions produce materially different outcomes. |
| F12 | INTERMITTENT | A failure occurs inconsistently across repeated comparable executions. |
| F13 | DELAYED | An operation or observation occurs later than its declared timing constraint. |
| F14 | CONCURRENT | Concurrent operations produce a race, conflict, or invalid interleaving. |
| F15 | PARTIAL | A multi-step operation completes only a subset of its required effects. |
| F16 | REVERSED | An ordering, direction, polarity, or precedence relation is inverted. |
| F17 | STALE | An outdated state, artifact, credential, or observation is used. |
| F18 | UNEXPECTED | Observed behavior is not represented by the current declared model. |
| F19 | CASCADING | A local failure propagates into dependent components or obligations. |
| F20 | RECOVERED | A failure occurred and a recovery path reported success; recovery still requires validation. |
| F21 | UNRECOVERABLE | The required state cannot be restored under the declared recovery policy. |
| F22 | UNOBSERVABLE | Required behavior or failure cannot be adequately detected or diagnosed. |
| F23 | UNVERIFIABLE | Available evidence cannot establish the required claim within its scope. |
| F24 | MISCLASSIFIED | An event has been assigned an unsupported or incorrect classification. |
| F25 | UNEXPLORED | A relevant candidate or region has not yet been investigated. |

## Search and assurance states

Search state is separate from assurance state. A candidate may be SEARCHED while its assurance remains BLOCKED; a previously ELIMINATED candidate may become REOPENED after new evidence.

## Validation

Run:

```bash
python tools/validate_uem_failure_matrix.py
python -m unittest discover -s tests -p 'test_uem_failure_matrix.py' -v
```

The validator checks the taxonomy contract and authority boundaries. It does not execute scenarios, inspect runtime handlers, establish semantic mappings, or prove exhaustive discovery.


## Integration dependency

The full repository test suite includes the UEM-to-TGA adapter regression tests, whose implementation is introduced by PR #1281. This matrix branch is temporarily based on `feat/uem-omega-scenario-engine`; after #1281 merges, retarget this PR to `main` and rerun the complete exact-head validation suite.
