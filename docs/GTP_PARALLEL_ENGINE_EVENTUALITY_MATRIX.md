# GTP-03–GTP-07 component eventuality matrix

**Scope:** bounded proof-search orchestration, finite counterexample adapter, immutable lemma catalogue, proof-artifact consistency audit, and outcome aggregation. This is a component-scoped inventory, not a claim that all future events have been enumerated.

## Lifecycle boundary

These modules are stateless/in-memory primitives. They do not implement a durable event store, cross-process recovery, cancellation, resource supervision, concurrency control, trusted identity, signed provenance, schema migration, or governed evidence-state transitions. Those responsibilities must reuse the repository's established event/evidence and TECT-X authorities; this PR does not create parallel registries.

GTP-03 reports a verifier-supplied `LEAN_ACCEPTED` result, not an independently checked theorem. GTP-06 checks consistency of a supplied record and is not a second Lean kernel. GTP-04 finite passes remain finite. GTP-07 metrics are descriptive only.

## Event inventory and status

| Event ID | Trigger / required response | Current status | Regression coverage |
|---|---|---|---|
| GTP03-E001 | Invalid theorem digest or candidate budget → reject before iteration | NOT_TESTED | invalid digest/budget test |
| GTP03-E002 | Malformed candidate or theorem mismatch → record and continue | NOT_TESTED | mismatch and malformed-candidate tests |
| GTP03-E003 | Iterator construction/iteration/look-ahead failure, verifier exception, malformed result, or unserializable record → preserve error classification | NOT_TESTED | verifier/stream exception, iterator construction, look-ahead failure, and unserializable-result tests |
| GTP03-E004 | Stream ends before or exactly at budget → EXHAUSTED | NOT_TESTED | exact-exhaustion test |
| GTP03-E005 | More candidates remain after budget → LIMIT_REACHED | NOT_TESTED | over-budget test |
| GTP03-E006 | LEAN_ACCEPTED with missing/empty artifact → reject | NOT_TESTED | MISSING: dedicated test |
| GTP04-E001 | Finite counterexample → return witness and finite scope, no universal proof | NOT_TESTED | finite counterexample test |
| GTP04-E002 | No counterexample/vacuous/limit → preserve finite status | NOT_TESTED | MISSING: no-counterexample and limit tests |
| GTP04-E003 | Predicate/domain iterator failure → exception propagates; no promotion | NOT_TESTED | MISSING: adapter failure test |
| GTP05-E001 | New or identical lemma → deterministic immutable registration | NOT_TESTED | registration/retrieval test |
| GTP05-E002 | Changed duplicate, duplicate catalogue ID, or digest tampering → reject | NOT_TESTED | collision/tamper/duplicate tests |
| GTP05-E003 | Malformed record or invalid limit → fail closed | NOT_TESTED | MISSING: malformed/limit tests |
| GTP06-E001 | Artifact/theorem/status/axiom mismatch → AUDIT_REJECTED | NOT_TESTED | digest and unapproved-axiom tests; theorem/status mismatch incomplete |
| GTP06-E002 | Missing/malformed axiom inventory → fail closed | NOT_TESTED | missing-inventory test; malformed-type test missing |
| GTP07-E001 | Duplicate IDs, invalid outcomes, malformed rows, empty set → reject or safe zero-case summary | NOT_TESTED | outcome separation only; other cases missing |
| GTP07-E002 | Unknown outcome/domain → reject unknown outcome; preserve UNSPECIFIED domain | NOT_TESTED | MISSING: unknown outcome/domain tests |
| GTP-ALL-E001 | Crash, timeout, cancellation, resource exhaustion, persistence/replay, concurrency, migration, stale evidence, provenance substitution | NOT_IMPLEMENTED | Outside stateless component scope |

Machine-readable inventory: [GTP parallel engine eventuality catalog](GTP_PARALLEL_ENGINE_EVENTUALITY_CATALOG.json), validated by [its JSON Schema](../schemas/gtp_parallel_eventuality_catalog.schema.json).

## Six-dimensional coverage

No percentage is assigned: the complete set of applicable tests has not yet been executed on the current exact head, and several listed eventualities have no dedicated tests. At this point:

- Detection: NOT_TESTED pending exact-head execution.
- Classification: NOT_TESTED pending exact-head execution.
- Handling: NOT_TESTED pending exact-head execution.
- Evidence: partial in-memory result fields only; durable append-only evidence is NOT_IMPLEMENTED.
- Recovery: NOT_IMPLEMENTED for restart, persistence, timeout, cancellation, and resource failure.
- Governance: claim promotion is disabled in these adapters; integration with TECT-X and CampaignEvidenceRegistry is NOT_IMPLEMENTED.

A documented event is not executable coverage. An event becomes PASS only after its named test and exact-head workflow evidence pass. The canonical event taxonomy mapping remains UNCLASSIFIED until reviewed against the repository's governing matrix.


## UEE assurance-model alignment (integration boundary)

The companion [Universal-Eventuality-Engineering](https://github.com/tltmgnt/Universal-Eventuality-Engineering) repository provides a reusable six-dimension record model and evidence-binding primitives. Its current dimensions are detection, classification, handling, persistence, governance, and verification. This GTP component matrix uses local event IDs and local implementation/test statuses; it is not the canonical E001–E160 taxonomy and must not claim those IDs or the 960 assessment obligations have been instantiated.

| UEE dimension | GTP component interpretation | Current boundary |
|---|---|---|
| Detection | Detect malformed inputs, stream/verifier failures, audit mismatches | Unit tests authored; exact-head CI pending |
| Classification | Distinguish rejection, error, exhaustion, finite limit, audit rejection | Local return statuses only; no canonical taxonomy mapping |
| Handling | Fail closed, preserve finite scope, reject tampered lemma records | Stateless handling; no durable event controller |
| Persistence | Preserve event/evidence records and exact artifact digests | Digests exist for selected artifacts; append-only event persistence is not implemented here |
| Governance | Prevent claim promotion and ProofRegistry mutation | Explicit false flags; no TECT-X authorization adapter |
| Verification | Focused regression, schema checks, Lean/kernel verification boundary | Focused tests authored; GTP-06 is not independent Lean-kernel replay |

**No false dimension equivalence:** UEE persistence is not interchangeable with the earlier IMIA evidence dimension, and UEE verification is not interchangeable with recovery. Recovery remains a separate lifecycle gap that must be represented in the eventuality event response and acceptance tests. Do not derive coverage percentages from documentation or authored tests; only exact-commit executed evidence may move a dimension to verified.

The UEE starter repository currently supplies a record schema and Rust validation core, not an approved populated E001–E160 taxonomy. Canonical event definitions, ownership, applicability, versioning, and six assessments per event require a separate controlled taxonomy review. The target 160 × 6 = 960 assessment obligations are a planned inventory size, not current coverage or verified implementation.
