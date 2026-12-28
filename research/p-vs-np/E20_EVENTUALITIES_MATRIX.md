# E20 eventualities matrix

| ID | Requirement | Evidence | Status |
|---|---|---|---|
| E20-01 | Exclude manifest from its own hash list | Workflow enumerates files excluding SHA256SUMS | IMPLEMENTED; PENDING CI |
| E20-02 | Verify manifest immediately | sha256sum -c SHA256SUMS | IMPLEMENTED; PENDING CI |
| E20-03 | Validate each E17 case | Three-way agreement, expected verdict, explicit verdict equality | IMPLEMENTED; PENDING CI |
| E20-04 | Validate each E18 case | Three-way agreement and expected boolean verdict across all checkers | IMPLEMENTED; PENDING CI |
| E20-05 | Verify pinned reference in both manifests | Exact commit check in E17 and E18 evidence | IMPLEMENTED; PENDING CI |
| E20-06 | Inspect exact-head artifact | Download and validate manifest plus evidence | PENDING |

## Context

E19 fresh-runner run `52358355111` succeeded and produced 8/8 E17 and 13/13 E18 matching outcomes. Artifact `18076297123` had archive digest `sha256:aa53f9825a99ad4abcd6b4e0ad0eafd4e797e1894517f8c462ba50f99ee274a7`. Inspection found the internal SHA256SUMS self-entry was invalid because the manifest was included while it was being written. E20 corrects that issue and strengthens case-level validation.

## Implementation

- Workflow: `.github/workflows/e19-independent-drat-reproduction.yml`
- Protocol: `research/p-vs-np/E20_EVIDENCE_MANIFEST_INTEGRITY.md`
- Branch: `assurance/e20-evidence-manifest-integrity`
- Workflow repair commit: `c6e4f4f57473b1ffa77dae17489cf1573c2aea3d`
- Protocol commit: `504a33aba74dc96345f215725165e55cb3c411eb`

## Governance

Do not mark E20 complete until exact-head CI passes and the artifact is downloaded and inspected. The manifest should cover all evidence files and exclude itself. Verify every listed hash independently. E20 remains finite-corpus assurance only; it does not establish full DRAT compatibility, formal proof, or any P-versus-NP result.
