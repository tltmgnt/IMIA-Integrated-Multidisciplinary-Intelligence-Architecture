# Cross-catalog eventuality reconciliation

## Purpose

The reconciliation engine reads the canonical E001-E160 catalog and universal registry plus four scoped inventories (PR repair, ALR scheduler, GTP parallel engine, and GTP-01 theorem contract). It reports local inventory identities, explicit approved canonical mappings, unmapped events, invalid/unapproved mapping claims, duplicate local IDs, exact-label duplicate candidates, and six-dimensional coverage distributions.

## Safety rules

- Local IDs remain local IDs; they are never converted into E-codes by proximity or name similarity.
- A canonical mapping is counted only when the local event names an existing E001-E160 ID and explicitly marks its classification or mapping status APPROVED / CANONICAL_APPROVED.
- Exact normalized label matches are duplicate candidates only. They are not semantic equivalence proofs and do not authorize canonical mapping.
- Missing coverage fields are reported as UNKNOWN, not PASS or NOT_APPLICABLE.
- A valid catalog and report do not demonstrate that runtime handlers, persistence, recovery, governance or tests work.

## Run

```bash
python scripts/reconcile_eventuality_catalogs.py
python scripts/reconcile_eventuality_catalogs.py --output build/eventuality-reconciliation.json
pytest -q tests/test_eventuality_reconciliation.py
ruff check scripts/reconcile_eventuality_catalogs.py tests/test_eventuality_reconciliation.py
```

The report includes a SHA-256 digest over the exact source file bytes to bind its inventory snapshot. It is deterministic for unchanged inputs. The tool does not write to the authoritative registries or change event mappings.

## TGA Ω interpretation

Each local event carries detection, classification, handling, evidence, recovery and governance statuses. The report aggregates these as inventory-level gap signals. These are not weighted into a single score: missing evidence or governance is a hard gap and cannot be offset by strong coverage in another dimension.

## Current boundaries

The initial integration deliberately avoids fuzzy semantic mapping. Exact-label duplicates are surfaced for human taxonomy review; broader similarity, dependency graph construction, approved canonical crosswalks and runtime evidence ingestion are later increments. The canonical catalog itself is checked for exact ordered E001-E160 identity, and the universal registry must contain the same 160 IDs.
