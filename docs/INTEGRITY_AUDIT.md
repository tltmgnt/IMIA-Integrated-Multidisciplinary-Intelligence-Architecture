# Integrity-aware scientific audits

IMIA 2.2 connects source fingerprints to the replayable single-claim audit.
Capture a baseline from caller-supplied bytes with `capture_baseline`, retain
it independently, then supply observations to `check_integrity` or
`reopen_if_changed`.

```python
from imia.integrity_audit import capture_baseline, reopen_if_changed

baseline = capture_baseline(bundle, {"e1": b"original"})
controller, report = reopen_if_changed(
    bundle, baseline, {"e1": (record, b"updated")}, "review-monitor")
assert report["outcomes"]["e1"] == "content_mismatch"
assert controller.claim(bundle["claim_id"])["status"] == "under_review"
```

The example assumes a supported audit containing exactly evidence e1 and
its corresponding EvidenceRecord. Observations may be omitted to indicate
missing evidence. Unknown IDs, incomplete baselines and invalid fingerprints
are rejected. Outcomes include match, missing, metadata_mismatch and
content_mismatch. A changed or missing source reopens a supported claim
in a newly replayed controller; it does not alter the original bundle or
automatically reject the claim. Other statuses are reported without transition.

## Boundaries

This is a single-claim, caller-driven workflow. It does not fetch sources,
authenticate reviewers or sources, establish scientific truth, or provide
signed or tamper-proof storage. Baselines must be independently retained.
A matching fingerprint only indicates matching supplied bytes and metadata.
The report and new controller are returned in memory; persistence and a
renewed review decision are separate caller responsibilities. No automatic
cross-claim dependency propagation is implemented.

Run the test suite with `pytest` from the project environment.
