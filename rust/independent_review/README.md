# IMIA independent review receipt verifier

This Rust CLI performs fail-closed integrity and binding checks for a single
independent statement-review receipt. It is deliberately read-only.

## Run

From the repository root, after official PDFs have been ingested:

```sh
cargo test --manifest-path rust/independent_review/Cargo.toml
cargo run --manifest-path rust/independent_review/Cargo.toml --bin verify-review-receipt -- \
  . research/paper1/review/receipts/P1-RH.json
```

The receipt path is an example; provide the actual immutable receipt file.

## Checks

- Campaign ID and official PDF URL agree with the official source register.
- The ingestion manifest reports valid integrity and agrees with the receipt hash.
- The content-addressed PDF bytes re-hash to the receipt's SHA-256.
- The exact transcription file exists at the pinned full Git commit.
- Reviewer independence declarations and the fidelity checklist satisfy the
  receipt decision.
- The signed review evidence file exists and matches its SHA-256.
- The campaign is still PENDING and has no previously attached receipt.

The verifier does not download files. It expects the official ingestion workflow's
manifest and content-addressed PDF store under `research/millennium/` and
`artifacts/millennium/`.

## Output interpretation

`INTEGRITY_CHECKS: PASS` means only that the tested local bytes and bindings
matched. `ACCEPTANCE_ELIGIBLE_PENDING_HUMAN_GOVERNANCE` is not an automatic
ledger transition and is not cryptographic proof of reviewer identity. The
identity-verification field is treated as a declaration only. The verifier
never edits the ledger or receipt.

No output from this tool establishes statement correctness, proof validity, or
resolution of a Millennium Prize Problem.
