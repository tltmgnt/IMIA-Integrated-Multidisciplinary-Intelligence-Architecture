# IMIA-ALR Rust Evidence Verifier

The Rust crate now includes a separately implemented verifier for `imia.alr-evidence-bundle/1.0` and a command-line entry point:

```bash
cargo test --manifest-path rust/independent_review/Cargo.toml
cargo build --manifest-path rust/independent_review/Cargo.toml --bin verify-alr-evidence
rust/independent_review/target/debug/verify-alr-evidence evidence-bundle.json
cat evidence-bundle.json | rust/independent_review/target/debug/verify-alr-evidence
```

The digest contract is UTF-8 canonical JSON with lexicographically sorted object keys, compact separators, finite JSON numbers only, and no ASCII-only escaping. Python uses json.dumps with sort_keys enabled, compact separators, allow_nan disabled, and ensure_ascii disabled; Rust uses sorted serde_json Value maps. A shared golden vector pins float and Unicode serialization behavior.

The verifier recomputes SHA-256 digests and checks synthetic-only execution, measurement/sample bindings, replay digests, guarded ledger transitions, and the no-claim-promotion gate. It emits a JSON verdict and exits nonzero for rejected evidence.

## Cross-language conformance

`tests/test_alr_rust_interop.py` creates a bundle using Python and passes that exact file to the Rust CLI. The focused CI job builds the Rust binary, runs Rust unit tests, and executes this interoperability test alongside the Python ALR regression suite.

This is implementation diversity, not proof of complete independence: both implementations follow the same published bundle contract and may share assumptions. A passing result verifies serialization and selected invariants for the tested fixture; it does not authenticate provenance, prove scientific truth, establish novelty, or reproduce a physical experiment.

All accepted ALR runs remain explicitly synthetic. Human review is required.


## Cross-language canonical JSON contract (repair follow-up)

The producer's content digest is calculated from compact, recursively key-sorted
JSON using Python's `json.dumps(sort_keys=True, separators=(",", ":"),
allow_nan=False, ensure_ascii=False)`, encoded as UTF-8. The verifier must
preserve the producer's JSON number token spelling as well as Unicode bytes:
Python and Rust can emit different lexical forms for equal floating-point
values, especially exponent notation and negative zero.

The Rust crate enables `serde_json/arbitrary_precision` so parsed JSON number
lexemes are retained during canonical reserialization. This is intended to
match Python's emitted number tokens for the original bundle bytes; it is not
a claim that the two runtimes implement a universal canonical JSON standard.
The ALR closed-loop replay digest now uses the same UTF-8 escaping policy as
the evidence bundle digest. The cross-language fixture includes Unicode in
the experiment and measurement fields and a small exponent-form uncertainty.

A fixed adversarial numeric vector checks `1e-06`, `1e-07`, `1e+20`, and
`-0.0` together with Unicode. Exact-head CI must pass this vector and the
Python-produced end-to-end bundle before this repair is accepted.

## Component-scoped eventuality inventory

The labels below are verifier-local identifiers, not canonical E001-E160
event IDs. They remain `UNCLASSIFIED` for canonical taxonomy dispatch until
the existing Universal Eventuality Registry is reviewed and a justified
mapping is recorded. This document does not create an event store or
reproduction registry.

| Local condition | Trigger / expected response | Existing or added executable oracle | Status at source head 7c07d8a |
|---|---|---|---|
| ALR-JSON-01 | Valid Python-produced bundle; verify digest and semantic invariants | `test_python_bundle_is_accepted_by_rust_verifier`, Rust valid-bundle unit test | NOT_TESTED |
| ALR-JSON-02 | Unicode in outer payload and replay result; preserve UTF-8 digest identity | Unicode interop fixture and Python replay canonicalizer | NOT_TESTED |
| ALR-JSON-03 | Exponent-form float / negative zero; preserve producer token spelling | Rust canonical JSON numeric adversarial vector; exponent-form interop uncertainty | NOT_TESTED |
| ALR-JSON-04 | Payload mutation or stale digest; reject | Rust tampering unit test; Python tamper regression | NOT_TESTED |
| ALR-JSON-05 | Physical-mode spoofing after recomputing digest; reject | Rust semantic negative unit test | NOT_TESTED |
| ALR-JSON-06 | Scientific-claim promotion after recomputing digest; reject | Rust claim-gate negative unit test | NOT_TESTED |
| ALR-JSON-07 | Missing or undeclared measurement sample; reject | Rust sample-binding negative unit test | NOT_TESTED |
| ALR-JSON-08 | Malformed JSON bytes; return INVALID_JSON and nonzero exit | CLI branch implemented; dedicated process-level regression pending | NOT_TESTED |
| ALR-JSON-09 | Missing file, unreadable file, or invalid argument count; return controlled nonzero exit | CLI branches implemented; dedicated process-level regression pending | NOT_TESTED |
| ALR-JSON-10 | Malformed ledger sequence, previous digest, event digest, or transition; reject | Rust ledger verifier and fixture tests; expanded malformed ledger corpus pending | NOT_TESTED |
| ALR-JSON-11 | Non-finite JSON number; reject parsing/canonicalization | Python producer uses allow_nan=False; Rust parser behavior not separately exercised here | NOT_TESTED |
| ALR-JSON-12 | Toolchain, dependency, compile, format, Clippy, or CI failure; preserve exact failure | Focused and aggregate CI workflows | PENDING |
| ALR-JSON-13 | Timeout, cancellation, process crash, or resource exhaustion | Host must record exception; verifier itself has no durable lifecycle controller | NOT_IMPLEMENTED here |
| ALR-JSON-14 | Missing/untrusted provenance or artifact substitution | Digest checks only; origin authentication remains outside this PR | NOT_IMPLEMENTED here |
| ALR-JSON-15 | Stale workflow result or branch changes after checks | Exact-SHA CI binding and PR gate; branch is currently behind main | BLOCKED pending reconciliation |

### Authority and lifecycle boundary

This crate is a stateless software-evidence verifier. It does not implement
the full CREATED-to-CLOSED research lifecycle, durable event occurrence
persistence, recovery orchestration, trusted signer identity, TECT-X
authorization, or independent reproduction. A successful verifier verdict
must not itself advance a claim to independently reproduced or governed.
Callers must use the existing ResearchEventStore for durable event history,
CampaignEvidenceRegistry for independent reproduction and claim dependencies,
and TECT-X for authorized claim transitions. Missing or unclassified
eventualities must remain blocked from promotion.

### Coverage accounting

The source tests and CI commands are present, but the exact source-head
workflow run for `7c07d8a` is queued at this report point. Therefore no
local eventuality is marked PASS at that head. Documentation and test
declarations do not count as executable coverage. Independent reproduction
has not been performed, and no formal proof of Rust/Python implementation
correspondence is claimed.
