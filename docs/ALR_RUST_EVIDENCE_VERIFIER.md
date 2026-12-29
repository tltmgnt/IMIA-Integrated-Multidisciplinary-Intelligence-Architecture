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
