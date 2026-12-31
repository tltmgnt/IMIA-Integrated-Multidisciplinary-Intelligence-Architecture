# IMIA Ω∞ — UEM Topological Gap Reporter

## Purpose

The `tools/report_uem_topological_gaps.py` utility provides a read-only topology report across the existing UEM 100-domain taxonomy, 140-scenario UEE matrix, canonical E001–E160 catalog, and review-gated UEM crosswalk.

This implementation deliberately reuses the repository's existing authorities. It does not add event IDs, duplicate registries, or infer semantic mappings from names.

## Run

```bash
python tools/report_uem_topological_gaps.py
python tools/report_uem_topological_gaps.py --format json
python tools/report_uem_topological_gaps.py --format json --output uem-gap-report.json
python tools/report_uem_topological_gaps.py --fail-on-unmapped
python -m unittest discover -s tests -p 'test_uem_topological_gaps.py' -v
```

The default report is informational and exits successfully when the source inventories are structurally valid, even when mapping gaps remain. `--fail-on-unmapped` is an explicit CI/acceptance gate that exits nonzero while any domain lacks an approved mapping.

## Topology semantics

- Taxonomy domains, operational scenarios, and canonical events are distinct node classes.
- Only explicit crosswalk rows create links.
- `PROPOSED` mappings are counted separately and never count as approved topology edges.
- `APPROVED` mappings must point to an existing target in the declared inventory.
- Duplicate targets, unknown IDs, inconsistent mapping status, and crosswalk count drift fail closed.
- Every domain reports all ten existing TGA dimensions as `NOT_ASSESSED`. A taxonomy mapping alone cannot establish functional, temporal, dependency, constraint, causal, evidence, recovery, governance, or learning coverage.

## Current baseline interpretation

At the implementation baseline, the UEM crosswalk contains 100 domains and zero approved mappings. The reporter therefore identifies 100 domains without approved crosswalk edges. This is a mapping-connectivity gap, not proof that no component-level implementation exists. The report does not promote runtime coverage or TECT-X status.

## Assurance boundaries

The reporter is a deterministic derived view. It does not execute handlers, authenticate evidence, independently reproduce behavior, authorize crosswalk decisions, or make TECT-X decisions. A passing reporter test validates report construction and fail-closed checks only.
