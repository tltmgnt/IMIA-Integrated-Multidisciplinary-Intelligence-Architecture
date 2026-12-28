# E20 — evidence manifest integrity and case-level acceptance

**Status:** implementation committed; exact-head CI and artifact inspection pending.

## Finding from E19

E19 run 52358355111 completed successfully on a fresh GitHub-hosted Ubuntu 24.04 runner. Its artifact summary reported 8 E17 cases and 13 E18 cases with zero failures, and all case-level records agreed with expected verdicts.

Post-run artifact inspection identified a manifest-construction defect: the `find | sha256sum | tee SHA256SUMS` pipeline could include `SHA256SUMS` itself while that file was still being written. The manifest consequently contained an invalid self-entry (the empty-file SHA-256). The artifact archive digest remained valid, but the internal file manifest was not a trustworthy complete integrity list.

## Repair

The E20 workflow update:

1. Writes `SHA256SUMS` only after enumerating evidence files while explicitly excluding the manifest itself.
2. Runs `sha256sum -c SHA256SUMS` immediately after creation.
3. Validates every E17 case's three-way agreement, expected verdict match, and explicit Rust/C++17/DRAT-trim verdict equality.
4. Validates every E18 case's three-way agreement and expected acceptance/rejection verdict across all three checkers.
5. Checks pinned reference identity in both E17 and E18 evidence manifests.

## Acceptance criteria

- Exact-head workflow succeeds.
- E17: exactly 8 cases, each with three-way agreement and expected verdict match.
- E18: exactly 13 cases, each with three-way agreement and expected verdict match.
- Pinned reference checkout equals `2e3b2dc0ecf938addbd779d42877b6ed69d9a985`.
- `SHA256SUMS` lists every evidence file except itself, and `sha256sum -c` passes.
- Downloaded artifact inspection confirms the manifest and all listed file hashes.

## Assurance boundary

E20 improves evidence integrity and explicit case-level acceptance. It does not create an independent checker implementation, formal proof, or a P-versus-NP result.
