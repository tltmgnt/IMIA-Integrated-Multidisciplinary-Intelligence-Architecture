# ALR-06 — Independent reproduction eventuality matrix

**Scope:** assessment of two supplied laboratory run manifests against a pinned input digest and source commit. This is a bounded, evolving inventory, not a claim of exhaustive failure enumeration.

## Authority and state boundary

This component compares declarations. It does not launch experiments, retrieve or rehash raw artifacts, authenticate operators, attest execution isolation, persist events, register campaigns, or authorize scientific-claim promotion. A matching declared output digest therefore returns `RECORDED_UNVERIFIED`, never `REPRODUCED`. A mismatch is retained as `NOT_REPRODUCED` based on the supplied declarations. Neither result establishes scientific truth.

The repository's `CampaignEvidenceRegistry` remains the authoritative campaign/reproduction validator; `ResearchEventStore` retains durable research events; TECT-X governs claim-state transitions. ALR-06 does not replace any of them.

## Event inventory

The machine-readable catalog is `schemas/alr_06_eventuality_catalog.json`, validated by `schemas/alr_06_eventuality_catalog.schema.json`.

| Event | Eventuality | Implementation status | Disposition |
|---|---|---|---|
| E001 | Malformed/incomplete manifest | Implemented | NOT_TESTED |
| E002 | Invalid digest or source SHA | Implemented | NOT_TESTED |
| E003 | Incomplete run | Implemented | NOT_TESTED |
| E004 | Pinned input/source mismatch | Implemented | NOT_TESTED |
| E005 | Duplicate run ID | Implemented | NOT_TESTED |
| E006 | Same operator | Implemented; identity not authenticated | NOT_TESTED |
| E007 | Same implementation | Implemented; implementation not attested | NOT_TESTED |
| E008 | Same environment digest | Implemented; environment not attested | NOT_TESTED |
| E009 | Command/toolchain disagreement | Implemented | NOT_TESTED |
| E010 | Declared output digest mismatch | Implemented; negative result retained | NOT_TESTED |
| E011 | Matching declared outputs | Implemented; result stays unverified | NOT_TESTED |
| E012 | Missing/substituted raw artifact | NOT_IMPLEMENTED | BLOCKED |
| E013 | False operator/environment independence | NOT_IMPLEMENTED | BLOCKED |
| E014 | Campaign registry validation/unavailability | NOT_IMPLEMENTED | BLOCKED |
| E015 | TECT-X authorization/rejection | NOT_IMPLEMENTED | BLOCKED |
| E016 | Persistence, duplicate submission, crash/recovery | NOT_IMPLEMENTED | BLOCKED |
| E017 | Unknown/new event intake | NOT_IMPLEMENTED | BLOCKED |

Every event defines trigger, preconditions, expected behavior, required response, state transition, evidence requirements, failure response, recovery path, terminal disposition, test reference, and governance requirement in the JSON catalog.

## Failure injection and acceptance tests

- Missing/extra manifest fields; non-mapping input; wrong JSON types.
- Uppercase, truncated, malformed, and non-SHA digests; malformed source commit.
- Incomplete execution; same run/operator/implementation/environment.
- Input/source mismatch; command/toolchain mismatch.
- Matching and mismatching output digest declarations.
- Deterministic assessment digest and mutation detection.
- No promotion despite matching declared outputs.
- Artifact substitution, identity spoofing, environment spoofing, registry outage, governance denial, duplicate persistence, crash/restart, and unknown events remain blocked until the relevant adapter exists.

The implemented test cases are in `tests/test_alr_independent_reproduction.py`; catalog/schema tests are in `tests/test_alr_06_eventuality_catalog.py`. Authored tests are not PASS evidence until executed on the exact PR head.

## Coverage

At the current pre-CI review point, none of the 17 event rows has an observed exact-head passing test result. Therefore:

| Dimension | PASS / total | Status |
|---|---:|---|
| Detection | 0 / 17 | NOT_TESTED |
| Classification | 0 / 17 | NOT_TESTED |
| Handling | 0 / 17 | NOT_TESTED |
| Evidence persistence | 0 / 17 | NOT_TESTED |
| Recovery | 0 / 17 | NOT_TESTED |
| Governance | 0 / 17 | NOT_TESTED |

The 11 implemented rows have authored tests but remain NOT_TESTED. Six rows are NOT_IMPLEMENTED/BLOCKED. No event is marked PASS. The multiplicative coverage score is not promoted from these unverified counts.

## Recovery and replay

No durable event journal is implemented in this assessor. Preserve both original run manifests and the assessment output as immutable inputs to the existing ResearchEventStore/CampaignEvidenceRegistry workflow. Corrected manifests must be new records linked to the prior attempt; never overwrite a failed or mismatching run. Re-run only after exact input, source, command, toolchain, artifact, operator, and environment provenance are independently validated.

## TGA-Ω gaps

- **Structural:** pure manifest comparator exists; no artifact resolver or registry adapter.
- **Connectivity:** no integration to CampaignEvidenceRegistry, ResearchEventStore, or TECT-X.
- **Evidence:** artifact bytes, operator identity, implementation identity, and environment isolation remain asserted rather than authenticated.
- **Transition/recovery:** no durable lifecycle, idempotent persistence, crash recovery, or supersession links.
- **Verification:** no exact-head CI result yet; independent reproduction and formal proof are not applicable to the comparator's current bounded software contract, and have not been performed.

**Acceptance:** keep PR open until exact-head tests pass, CI dependencies are complete, and review confirms that all returned statuses remain bounded and cannot promote claims.
