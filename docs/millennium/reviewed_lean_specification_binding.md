# Reviewed mathematical specification binding

The v2 runner requires a JSON manifest using schema `imia.reviewed-lean-specification.v1`.
Required fields: `specification_id`, `target_claim_id`, `theorem_name`,
`source_path`, `source_sha256`, exact reviewed `proposition`, `reviewer`,
ISO-8601 `reviewed_at`, and `review_attestation`.

Example:
```json
{"schema":"imia.reviewed-lean-specification.v1","specification_id":"SPEC-001","target_claim_id":"CLAIM-001","theorem_name":"IMIA.Candidate.lemma","source_path":"IMIA/Candidate.lean","source_sha256":"<64 lowercase hex characters>","proposition":"Exact reviewed proposition.","reviewer":"Reviewer identity","reviewed_at":"2026-12-21T12:00:00Z","review_attestation":"I reviewed the declaration and attest that it encodes the proposition."}
```

Run:
```bash
python -m imia.lean_sublemma_runner formal/lean/IMIA/Candidate.lean --project-dir formal/lean --specification specs/SPEC-001.json --output artifacts/lean-checks/SPEC-001.json
```

The runner binds theorem, source path, and source digest to the review manifest.
The manifest is a review record, not a cryptographic signature: reviewer identity
is not independently authenticated, and semantic equivalence between prose and
Lean syntax remains a human responsibility. Review assumptions, imports, and
Lean's axiom report. Lean elaboration is not sandboxed; never execute untrusted
model-generated source. No registry write, claim promotion, or Millennium
solution status is possible through this adapter.
