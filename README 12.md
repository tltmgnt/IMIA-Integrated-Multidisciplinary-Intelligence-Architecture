# TKI-Ω Phase 4: dependency revalidation prototype

Extends the Phase 3 temporal store and review gate with a persistent revalidation queue. Python 3 standard library only. Run `python -m unittest discover -v` from this directory.

## Workflow
1. Open `Revalidation(path)` with a SQLite database path.
2. Record claims via `r.store.append(...)` and reviews via `r.gate.transition(...)`.
3. On an explicitly detected change, call `r.enqueue(event_id, root, valid_at, known_at, reason)`. This snapshots the root and its transitive dependents using the temporal store at the supplied times. Repeat the same event ID and payload safely; conflicting reuse raises an error.
4. Inspect `r.items()` and `r.pending(claim)`. After a fresh supported or reproduced review for the claim version, call `r.resolve(event_id, claim, version, review_seq)` using the latest review sequence. A review predating the queue event cannot resolve it.
5. Close with `r.close()`.

## Example
```python
from revalidation import Revalidation
r = Revalidation('research.sqlite')
r.store.append('A', 'Premise', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')
r.store.append('B', 'Conclusion', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z', dependencies=['A'])
print(r.enqueue('change-001', 'A', '2026-02-01T00:00:00Z', '2026-02-01T00:00:00Z', 'Premise changed'))
r.close()
```

## Limitations
Change detection is caller-triggered, not automatic on append. The dependency snapshot uses the specified temporal view, so removed dependencies may require a separate event using the earlier view. Queue status is a separate advisory gate: consumers must check pending items before treating a claim as accepted. Resolution checks a fresh accepted review for the supplied claim and version, but does not establish that the version is current or that evidence is valid. The gate does not authenticate reviewers. New changes require new event IDs. No distributed coordination, independent reproduction enforcement, or six-campaign integration is implemented. Use a fresh database for this prototype; no schema migration tooling is provided.

## Validation
`TEST_RESULTS.txt` records the local unittest run (20 tests, synthetic fixtures). This is not independent scientific validation or GitHub CI. No repository changes or pull request are included.
