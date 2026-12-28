# PR #978 — DRAT Acceptance Gates

**Rule:** no gate is PASS without evidence tied to exact commit SHA and declared DRAT profile.

| Gate | Required evidence | Status at matrix introduction |
|---|---|---|
| G0 Specification | Pinned grammar/profile, reference-backed decisions | OPEN — profile draft added |
| G1 Parser | Full token-stream grammar and malformed/truncated corpus | OPEN — line-framing gap identified |
| G2 RUP/RAT | Focused tests, bounded oracle, broader property coverage | PARTIAL — focused and bounded tests exist |
| G3 State/deletion | Multiset semantics and deletion behavior against reference | OPEN |
| G4 CLI/API | Valid, invalid, incomplete, digest mismatch, resource paths | NOT EVIDENCED here |
| G5 Independent | Pinned drat-trim/rate agreement | OPEN |
| G6 Lean | Kernel-checked soundness and refinement obligations | OPEN |
| G7 Adversarial | Fuzzing, failure injection, resource/no-panic evidence | OPEN |
| G8 CI | Exact-head format, tests, Clippy, integration results | MUST RECHECK |
| G9 Governance | Continuity, hashes, scope, reviewer disposition | OPEN |

## Acceptance decision

**NOT RELEASE-ACCEPTED.** Matrix documents are governance artifacts, not proof of checker correctness. Keep PR open; do not merge based on document completion.
