# ALR-05 engineering continuity

- **PR:** #1128 — ALR-05 TECT-X governance receipt integration.
- **Branch:** feat/alr-05-tect-governance.
- **Reference implementation pattern:** PR #1130 — isolated primitive modules, explicit non-promotion boundaries, focused regression suite, and path-filtered CI. PR #1130 is a separate GTP subsystem and is not a code dependency.
- **Initial head:** 1496649ed1aa3d21dd44c477fc64dad33742fa7c.
- **Objective:** append approval-bound receipts for TECT-X transitions already authorized upstream.
- **Initial implementation:** bound transition and approval digests, claim, state change, source event, registry digest, approver, reviewer and commit; rejected unapproved/self-approved requests; exact retries were intended idempotent.
- **Review findings:** retries were considered identical using only transition digest, allowing changed approval identity/metadata to be treated as an exact retry; state values were not type-checked before set membership; commit SHA was only checked for non-emptiness; no dedicated focused workflow was present.
- **Repair commits:**
  - c625ed5b7cc12cdd03a9d3bc4302b8bc958118a4 — strict binding and retry handling.
  - 057ffea3a46ed16e4fd3031f67a66fefca201881 — expanded adversarial regression tests.
  - addf6977d7b435f9d038d65f8b7e97f6162da435 — focused ALR TECT-X workflow.
- **Corrected behavior:** retries require identical transition digest, approval digest, and reviewer; reused IDs with changed bindings reject. Concurrent append conflicts are re-read and accepted only if the exact receipt is already present. State types and commit SHA format are validated before persistence.
- **Tests authored:** valid receipt and authority boundary; malformed states, commit and digest; unapproved and self-approved requests; transition binding; exact retry; changed approval/transition collision; distinct transition ID.
- **Verification:** exact-head workflow and clean-checkout reproduction pending. No PASS is claimed until logs are observed.
- **Independent reproduction:** NOT PERFORMED.
- **Known limitations:** approver/reviewer authentication and external source-event authenticity remain upstream responsibilities. Concurrency stress and SQLite fault-injection tests remain pending. A receipt is not claim promotion or proof.
- **Disposition:** IMPLEMENTED; TESTED status pending CI; VERIFIED pending.


## Recursive assurance update — eventuality and recovery hardening

- Latest implementation snapshot before this record: d23a3c2d0411d5d236536c1a129fe62e7e659e68.
- Observed baseline workflow failure: push ALR run 52649324544, job 162930423503, failed during collection of pre-existing signed-evidence and trusted-key tests because cryptography was not installed. The focused ALR-05 PR workflow 52649326624, job 162930430111, passed Ruff, 9 initial tests, and compilation at original head 1ed6dfb. The failure was an existing CI dependency omission, not a failure in ALR-05 code.
- Repair: ALR workflow dependency install now includes the existing annotation-test extra, which declares cryptography. ALR-05 focused workflow now validates the local event catalog against its JSON Schema.
- Code hardening: duplicate receipts for one transition ID are now rejected rather than returning the first matching record. Added regression tests for a simulated concurrent identical append, append failure, post-append verification interruption/retry, invalid session/reviewer, and duplicate receipt history.
- Event inventory: added 18 local ALR05-E001–E018 records and a JSON Schema. IDs are component-local; no canonical E001–E160 mapping is asserted. Identity/source authenticity and schema migration remain NOT_IMPLEMENTED; storage timeout/resource fault injection remains NOT_TESTED.
- Exact-head status: latest head at record preparation is d23a3c2d0411d5d236536c1a129fe62e7e659e68. No workflow run was yet returned for this head. New tests/catalog validation are NOT_TESTED until a completed exact-head run is inspected.
- Branch ancestry: compare against feat/alr-assurance-contract reports 17 ahead / 24 behind and mergeable=false. No rebase/merge performed. Keep draft.
- Independent reproduction: NOT PERFORMED. Formal proof: NOT APPLICABLE to this Python persistence adapter; no Lean refinement proof exists.
- Next: inspect exact-head focused ALR-05 and full ALR runs, then reconcile base ancestry and rerun all required checks.
