# ALR shared assurance contract — continuity record

- **PR:** #1126 — https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1126
- **Branch:** `feat/alr-assurance-contract`
- **Repair commits:** `78ef010fd88dd6d960d85022bee8a3adf85baf84` (workflow scope/trigger); `7be8a2426e3de2c80e10060de2b9b8897366e742` (adversarial contract tests).
- **Exact inspected head:** `7be8a2426e3de2c80e10060de2b9b8897366e742`.
- **Scope:** deterministic UTF-8 JSON serialization, SHA-256 digests, strict versioned assurance-record envelope. The digest is an integrity checksum, not a signature, trust root, or scientific truth oracle.
- **Initial structural failure:** the ALR workflow compile and pytest commands referenced three absent parallel-track modules and their test files (`alr_recovery_anchor`, `alr_tect_governance`, `alr_independent_reproduction`). This PR changes only the shared assurance contract; those missing files were removed from this workflow's command lists rather than assumed to exist.
- **Trigger repair:** the pull-request base-branch filter now includes `feat/alr-*`, allowing this stacked PR's base branch to match. Push and PR path filters retain the shared-contract scope.
- **Test expansion:** focused tests now cover UTF-8/order stability, non-finite and unsupported values, record tampering, missing/extra fields, unknown contract version, previous-digest validation, malformed digests, blank fields, SHA-256 known vector, and the distinction between checksum integrity and trust.
- **CI evidence at exact head:** push-triggered generic CI run `52649477637` and curriculum evidence run `52649479057` both reported FAILURE. GitHub's jobs endpoint returned an empty job list for both; causes remain UNKNOWN / UNCLASSIFIED. No step-level root cause can be inferred. The focused ALR workflow was not present in the returned pull_request-triggered runs, and no focused ALR PASS is established.
- **Independent reproduction:** NOT PERFORMED.
- **Eventuality disposition:** contract-specific positive and negative test cases are IMPLEMENTED in source but NOT TESTED in an observed exact-head run. Recovery, durable event history, TECT-X governance, cross-language agreement, and independent reproduction are outside this PR's actual changed scope and remain NOT IMPLEMENTED / NOT VERIFIED here.
- **Overall disposition:** IMPLEMENTED; EXACT-HEAD VERIFICATION BLOCKED; INDEPENDENT REPRODUCTION PENDING. Do not merge or promote this assurance contract as verified until actionable CI logs and a clean-checkout reproduction are available.
