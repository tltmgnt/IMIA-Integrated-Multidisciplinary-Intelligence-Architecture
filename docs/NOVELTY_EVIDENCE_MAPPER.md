# Novelty evidence mapper

The script scripts/map_novelty_evidence.py creates a machine-readable, local repository path map for the novelty clusters in docs/IMIA_NOVELTY_REGISTER.md.

Run it from the repository root with python scripts/map_novelty_evidence.py. The default output is artifacts/novelty-evidence-map.json. Override paths with --root, --register, and --output.

For each N-### section, the mapper extracts the first Evidence line, resolves inline-code repository paths against the selected checkout, records missing paths, and extracts explicit PR-number references.

## Assurance boundary

This is a deterministic local path-presence inventory, not a GitHub evidence harvester. It does not query PR state, commits, CI, release artifacts, test outcomes, or external sources. A present path is not evidence that code is complete, correct, executed, or scientifically valid. Implementation, CI, scientific-validity, and prior-art fields remain explicitly unassessed. No claim promotion is authorized.

A later increment may add authenticated GitHub metadata collection, but must preserve exact commit/PR binding and distinguish unavailable, stale, failing, and successful checks.
