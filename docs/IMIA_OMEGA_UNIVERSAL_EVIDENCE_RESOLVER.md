# IMIA Ω∞ Universal Evidence Resolver — Phase 2

**Status:** Proposed implementation  
**Designed to integrate with:** Universal Assurance Integration Phase 1 (PR #1062); resolver core is independently usable.

## Purpose

Resolve evidence references to actual repository artifacts and verify byte
identity against a declared SHA-256 digest. The resolver is read-only and
bounded. It does not establish authorship, scientific validity, independence,
or authorization.

## Contract

`EvidenceArtifactRef` contains an evidence identifier, repository-relative
POSIX path, expected lowercase SHA-256 digest, and optional media type/source
commit metadata.

`resolve_evidence(root, references, max_bytes=...)` returns an ordered
`EvidenceResolutionReport` with per-reference outcomes:

- `VERIFIED`
- `MISSING`
- `DIGEST_MISMATCH`
- `INVALID_REFERENCE`
- `UNSAFE_PATH`
- `NOT_REGULAR_FILE`
- `TOO_LARGE`
- `READ_ERROR`

The resolver rejects absolute paths, traversal, backslash paths, symlink
components, non-regular files, malformed digests, and artifacts exceeding the
configured byte ceiling. It opens the final file without following a symlink
where the platform supports `O_NOFOLLOW`, checks the opened descriptor, and
streams bytes through SHA-256.

## Contract compatibility

`check_contract_compatibility` checks exact module/version membership in a
caller-supplied registry. It does not infer compatibility, migrate envelopes,
or silently coerce versions.

## Security boundaries

- SHA-256 confirms byte equality with a declared digest, not provenance or
  authenticity of the party who supplied that digest.
- A repository-local artifact is not automatically trusted.
- The resolver does not accept URLs, fetch network resources, execute artifacts,
  deserialize arbitrary object formats, or read HMAC keys.
- HMAC-authenticated durable approval receipts remain governed by Module 14.16
  and the existing host-provisioned key boundary.
- Filesystem races involving replacement of ancestor directories are mitigated
  by component checks and final-file no-follow opening, but stronger
  descriptor-relative traversal may be required for hostile multi-user hosts.
- Reports are observational and never authorize or promote claims.

## Acceptance criteria

1. Correctly identify matching and mismatching artifact bytes.
2. Reject path traversal, absolute paths, backslashes, and symlinks.
3. Enforce a configurable size limit before and during streaming.
4. Report missing files, non-regular files, malformed digests, and read errors.
5. Check exact module/contract-version compatibility without migration.
6. Preserve reference order and never mutate artifacts or governance state.

## Next phase

Add adapters that translate module-specific evidence records into
`EvidenceArtifactRef`, then create a read-only assurance report joining
envelope digests, resolved artifacts, module versions, and verification
receipts. Preserve the separation between artifact integrity, source
authenticity, proof validity, and TECT authorization.
