# TECT-X novelty claim registry

**Status:** first single-process implementation; not a production authority or novelty certification service.

## Purpose

`imia.novelty_registry.NoveltyRegistry` provides a dedicated, fail-closed lifecycle for novelty hypotheses registered in the IMIA novelty dossier. It complements, rather than replaces, `imia.tect_controller.Controller` and the repository's existing evidence registries. It does not create a competing general scientific-claim registry.

The initial API supports registering a falsifiable claim, attaching evidence references, requesting one sequential state transition, and inspecting the current claim and transition history.

## Lifecycle

`DRAFT → REGISTERED → PREREGISTERED → IMPLEMENTED → TESTED → EVALUATED → INDEPENDENTLY_REPRODUCED → HUMAN_REVIEWED`

After human review, an independent panel decision may produce one terminal disposition:

- `SUPPORTED`
- `NARROWED` (requires a revised, explicit claim statement)
- `REJECTED`
- `INCONCLUSIVE`

Transitions cannot be skipped or reversed. A terminal disposition cannot be reopened through this initial API; a new evaluation cycle requires a new versioned claim in a future increment.

## Evidence requirements

| Transition | Required evidence kind | Additional gate |
|---|---|---|
| REGISTERED | `prior_art`, `falsifier` | Claim has a prior-art boundary, at least one falsifier, and component references |
| PREREGISTERED | `protocol`, `baseline`, `acceptance_threshold` | Evaluation design and criteria recorded before evaluation |
| IMPLEMENTED | `implementation` | Full 40-character commit SHA; implementation evidence bound to that SHA |
| TESTED | `test_result` | Evidence bound to the current implementation SHA |
| EVALUATED | `comparative_result` | Evidence bound to the current implementation SHA |
| INDEPENDENTLY_REPRODUCED | `reproduction` | Evidence marks independent reproduction and actor differs from claim owner |
| HUMAN_REVIEWED | `human_review` | Reviewer differs from claim owner and conflict declaration is recorded |
| Final disposition | `panel_decision` | Decision actor differs from owner and conflict declaration is recorded |

All evidence IDs must be registered before use and unique within a claim. After implementation, new evidence and transitions must bind to the exact current implementation commit. Mismatched or stale evidence is rejected before state mutation.

## Example

```python
from imia.novelty_registry import Evidence, NoveltyRegistry

registry = NoveltyRegistry()
registry.register_claim(
    "N1",
    owner="research-team",
    statement="Unified epistemic governance improves cross-workflow assurance.",
    prior_art_boundary="Governance and provenance are established prior art.",
    falsifiers=["Matched baselines perform equivalently."],
    components=["src/imia/tect_controller.py"],
)

registry.add_evidence(
    "N1",
    Evidence("pa-1", "prior_art", "researcher", "artifact://prior-art"),
)
registry.add_evidence(
    "N1",
    Evidence("f-1", "falsifier", "researcher", "artifact://falsifier"),
)
registry.transition(
    "N1", "REGISTERED", "research-team", "Scope and falsifier registered",
    ["pa-1", "f-1"],
)
```

The remaining lifecycle requires the evidence kinds and exact-commit binding described above. The example intentionally stops at registration.

## Explicit limitations

- In-memory, single-process state only; no persistence, transaction recovery, concurrency control, signatures, or tamper-evident event log.
- Evidence references, actor names, independence flags, conflict declarations, and artifact locations are caller-supplied. This module does not fetch artifacts, verify digests, authenticate identities, or independently determine reviewer independence.
- A 40-character commit string is format-checked and compared; the module does not query Git to establish that the commit exists or contains the claimed implementation.
- A test result is not scientific validation. Comparative evidence is not independent reproduction. A reproduction record is not authenticated by this registry.
- Human-review and panel-decision gates enforce declared metadata only; they do not establish institutional authority or eliminate conflicts of interest.
- No automatic promotion, external action, merge, or research execution is authorized.
- This novelty-specific lifecycle does not mutate ordinary scientific claim states or certify mathematical theorems.

## Validation

Run:

```bash
pytest tests/test_novelty_registry.py
ruff check src/imia/novelty_registry.py tests/test_novelty_registry.py
```

The test suite exercises sequential transitions, required evidence, exact-commit binding, stale evidence, independent reproduction, reviewer separation, final panel decisions, and non-mutation after rejected transitions. Passing tests validate only these implemented software contracts.


## Evidence dependency invalidation (M2)

Evidence may declare `depends_on` as a tuple of evidence IDs already registered on the same claim. This makes dependency references claim-local and acyclic by construction: an evidence item can depend only on earlier records, never on itself or a future record. New evidence cannot depend on an already-invalidated record. Cross-claim evidence reuse is not supported by this increment.

`invalidate_evidence(claim_id, evidence_id, actor, rationale)` marks the selected evidence and every transitive dependent as invalid. Records are retained; invalidation is appended to transition history with an `EVIDENCE_INVALIDATED` event marker. A repeated invalidation is rejected rather than silently rewriting history.

`invalidate_commit(...)` validates a full hexadecimal commit SHA and invalidates all prior commit-bound evidence whose commit differs from the supplied current implementation SHA, including transitive dependents. It does not claim that the new commit has been built or tested.

When any evidence is invalidated, `claim()` reports `state=REVALIDATION_REQUIRED` and retains the prior lifecycle state separately as `recorded_state`. Further lifecycle transitions fail closed until a new claim revision is created and re-evaluated. The prior disposition is not erased from history, but it must not be presented as currently supported.

Dependencies are caller-declared references, not verified provenance. The registry does not fetch artifacts, compute hashes, authenticate actors, establish dependency completeness, or decide whether a changed commit is scientifically material. A new claim revision/revalidation workflow and durable event persistence remain future work.
