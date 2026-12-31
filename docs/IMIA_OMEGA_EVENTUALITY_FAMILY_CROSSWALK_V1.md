# IMIA Ω∞ — Eventuality Family Crosswalk v1

## Purpose

This increment implements the 24 broad eventuality families as a candidate-only overlay on the existing 140-scenario UEE operational matrix.

It does not create a second canonical event catalog, assign E001–E160 identifiers, claim event-handler coverage, or replace the existing ResearchEventStore, CampaignEvidenceRegistry, UEE crosswalk, or TECT-X authority.

## Authority boundaries

- `FAM-01` through `FAM-24` are family identifiers local to this overlay.
- `candidate_domain_refs` and `candidate_scenario_refs` are discovery links, not semantic approvals.
- `canonical_event_links` remains empty until the existing human-reviewed UEE crosswalk process authorizes a mapping.
- `coverage_status` remains `NOT_ESTABLISHED`; cataloguing a scenario is not evidence that a handler works.
- Runtime occurrences remain in ResearchEventStore; independent reproduction remains in CampaignEvidenceRegistry; claim governance remains in TECT-X.

## The 24 families

| Family | Scope | Candidate UEE domains |
|---|---|---|
| FAM-01 | Mission and requirements | intake |
| FAM-02 | Repository discovery | repository |
| FAM-03 | Source code and syntax | diagnosis, repair |
| FAM-04 | Dependencies and environments | repair, testing, reporting |
| FAM-05 | Tests and regressions | testing |
| FAM-06 | CI/CD infrastructure | testing, reporting |
| FAM-07 | Agent communication | workers, cross_domain |
| FAM-08 | Agent reasoning and reliability | diagnosis, workers, independent |
| FAM-09 | Evidence and provenance | evidence, independent, cross_domain |
| FAM-10 | Security and adversarial attacks | security, cross_domain |
| FAM-11 | Data and state integrity | evidence, recovery |
| FAM-12 | Concurrency and distributed execution | workers, recovery, cross_domain |
| FAM-13 | Recovery and rollback | recovery, cross_domain |
| FAM-14 | Formal verification | testing, independent |
| FAM-15 | TGA Ω and optimization | diagnosis, cross_domain |
| FAM-16 | TECT-X decisions | governance, evidence, cross_domain |
| FAM-17 | Human authorization | governance |
| FAM-18 | Release and deployment | governance, reporting, cross_domain |
| FAM-19 | Monitoring and incidents | reporting, recovery |
| FAM-20 | Legal, compliance and policy | governance, security |
| FAM-21 | Resource and performance | repair, testing, reporting |
| FAM-22 | External services and integrations | repository, workers, testing |
| FAM-23 | Knowledge and learning | diagnosis, evidence, reporting |
| FAM-24 | Unknown and emergent events | cross_domain |

Each family links to existing scenario IDs from `docs/UEE_EVENTUALITY_MATRIX_V1.json`. The source matrix Git blob SHA is pinned in the JSON crosswalk and checked by the validator. If that source changes, this crosswalk must be reconciled and regenerated.

## Validation

```bash
python scripts/validate_omega_eventuality_family_crosswalk.py
python -m pytest -q tests/test_omega_eventuality_family_crosswalk.py
```

The validator checks source digest freshness, exact family inventory, unique family IDs, valid domain/scenario references, family-to-scenario consistency, candidate-only semantics, and absence of canonical event mappings or coverage claims.

## Assurance limitation

A passing validator establishes structural consistency of this crosswalk only. It does not prove complete eventuality discovery, semantic equivalence, executable handling, recovery, independent reproduction, or TECT-X acceptance.
