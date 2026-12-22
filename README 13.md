# TKI-Ω Phase 5: structured change detection

Python standard library only. Run `python -m unittest discover -v` from this directory.

## Usage

```python
from detection import Detector
d = Detector('research.sqlite')
t = '2026-01-01T00:00:00Z'
u = '2026-02-01T00:00:00Z'
d.r.store.append('A', 'Initial claim', t, t)
d.r.store.append('B', 'Dependent claim', t, t, dependencies=['A'])
d.r.store.append('A', 'Revised claim', t, u)
print(d.scan(u, u))  # queues A and B
print(d.r.items())
print(d.conflicts(u, u, {'A': ('scope:proposition', True),
                          'B': ('scope:proposition', False)}))
d.close()
```

## Scope and limitations

The detector scans recorded versions effective at a specified valid time and compares canonical structured content, ignoring ordering of dependency and evidence lists. Changes generate deterministic event IDs per valid time and version. The persistent outbox dispatches to the Phase 4 idempotent queue and can be retried after interruption. Call scan after ingestion or on a schedule; there is no background watcher or atomic ingestion hook. Scans are full-history and intended for small datasets. Different valid times produce separate events. A changed interval that excludes the selected valid time is not detected by this scan; interval expiration and deletion require future work. Backdated recorded times are allowed; production ingestion should enforce trusted clocks and immutable sequence-based snapshots.

Conflict screening requires caller-supplied scoped proposition keys and boolean polarity for the versions returned by replay. It does not infer meaning from text, establish logical inconsistency beyond exact opposite assertions, or determine scientific truth. It reports candidates only and does not automatically queue conflicts. The queue remains advisory; consumers must check pending status. Existing gate and queue limitations remain. No external evidence validation, independent reproduction, or GitHub CI has been performed.

## Progression

Phase 4 provided manual change events and persistent dependency revalidation. Phase 5 adds repeatable structured change scans, retryable dispatch, and explicit-polarity conflict screening. Phase 6 should enforce independent reproduction and integrate a fail-closed acceptance check.
