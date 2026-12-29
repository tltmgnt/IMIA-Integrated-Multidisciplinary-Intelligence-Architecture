# IMIA Ω∞ Assurance Orchestrator v2

The Rust controller runs seven required technical gates against one exact commit. Human governance certification is a separate, optional release-level decision.

- Seven passing technical gates produce **EligibleForGovernance** (85/100). This is a successful technical run and does not require a human signature.
- **Certified** (100/100) is reserved for an explicitly requested release or external assurance decision. It requires a detached Ed25519 signature from a human approver whose public key, identity, and role are active in the protected repository trust registry.
- Governance cannot be supplied as a command in the TSV, self-recorded through the assessment API, or passed by setting an `independent=true` flag.

A technical pass is not mathematical proof or scientific truth. A signed approval records human authorization; it does not prove the underlying claims.

## Build and test

```bash
cargo test --manifest-path assurance/Cargo.toml --locked
cargo run --manifest-path assurance/Cargo.toml --locked -- plan
```

OpenSSL 3 (or a compatible OpenSSL supporting Ed25519 `pkeyutl -rawin`) is required only when optional governance certification is requested.

## Run technical gates (normal development workflow)

Configure exactly seven technical gates in a local `gates.tsv`; do not add a governance command. Each non-comment row has six tab-separated fields: gate ID, agent identity, working directory relative to repository root, executable, semicolon-separated arguments, and independent flag.

```bash
cargo run --manifest-path assurance/Cargo.toml --locked -- run \
  /path/to/checkout FULL_40_CHAR_SHA \
  /path/to/gates.tsv /path/to/assurance-report.json
```

The runner checks checkout HEAD before executing any gate and retains command output in per-gate evidence logs. If all seven technical gates pass, it writes an `EligibleForGovernance` report and exits successfully. A failed or incomplete technical gate remains a nonzero result. No governance key, signature, or evidence manifest is needed for this workflow.

## Optional release-level human certification

To request certification, supply both approval files as the final two arguments:

```bash
cargo run --manifest-path assurance/Cargo.toml --locked -- run \
  /path/to/checkout FULL_40_CHAR_SHA \
  /path/to/gates.tsv /path/to/assurance-report.json \
  /path/to/approval.tsv /path/to/evidence-manifest.json
```

The runner then verifies the detached signature, exact commit binding, evidence-manifest SHA-256, trusted key/identity/role, and approver independence. A missing, malformed, stale, untrusted, tampered, or invalid approval blocks **certification**, not the already-completed technical result. Supplying only one of the two optional files is an invocation error. The report is written before returning that error.

### Trust anchor

The trust anchor is read from the common ancestor (Git merge base) of the target commit and locally fetched protected `origin/main`, never from the candidate working tree. Run `git fetch origin main` before certification. The verifier loads the registry and PEM key with `git show` from that trusted snapshot. A key/role change must first be reviewed and merged to protected `main`; then rebase the target branch so the new key is in its trusted merge base.

Trust files:
- `assurance/trust/governance-approvers.tsv`: tab-separated `key_id, approver_id, role, status` records.
- `assurance/trust/governance-approvers/<key_id>.pem`: corresponding trusted Ed25519 public key.

Only entries explicitly marked `active` are accepted. Add or revoke approvers through a separately reviewed repository change subject to branch protection. The public key is not secret. The private signing key must remain with the authorized human approver and must never be committed.

### Create a signing key (approver, once)

```bash
openssl genpkey -algorithm ED25519 -out approver-private.pem
openssl pkey -in approver-private.pem -pubout -out approver-public.pem
```

Have trust maintainers review and add the public key under a unique key ID, plus one active registry row. Example (replace all values):

```text
reviewer-2026-01<TAB>human-reviewer-id<TAB>independent-reviewer<TAB>active
```

The PEM must be committed as `assurance/trust/governance-approvers/reviewer-2026-01.pem`. Never commit the private key.

### Prepare and sign an approval

The UTF-8 key/value approval record has exactly these fields:

```text
approver_id=human-reviewer-id
key_id=reviewer-2026-01
role=independent-reviewer
commit=FULL_40_CHAR_SHA
decision=approve
signed_at_utc=2026-12-27T18:30:00Z
evidence_sha256=64_HEX_CHARACTERS
signature_file=governance/approval.sig
```

The manifest digest is the SHA-256 of the exact evidence-manifest bytes:

```bash
openssl dgst -sha256 evidence-manifest.json
```

The signature covers this exact UTF-8 payload (LF newlines, final LF included):

```text
IMIA-OMEGA-GOVERNANCE-APPROVAL-V1
commit=FULL_40_CHAR_SHA
approver_id=human-reviewer-id
key_id=reviewer-2026-01
role=independent-reviewer
decision=approve
signed_at_utc=2026-12-27T18:30:00Z
evidence_sha256=64_HEX_CHARACTERS
```

Save those payload bytes as `approval.payload`, then sign:

```bash
openssl pkeyutl -sign -rawin -inkey approver-private.pem \
  -in approval.payload -out governance/approval.sig
```

The verifier reconstructs the payload, hashes the supplied manifest, checks the key/identity/role against the trusted registry, and verifies the detached Ed25519 signature. The signature path must be repository-relative and cannot traverse parent directories.

## Decisions and weights

| Gate | Weight | Requirement |
|---|---:|---|
| Repository identity | 10 | Required technical |
| Clean-room reproduction | 15 | Required technical |
| Lean formal | 15 | Required technical |
| Rust validation | 10 | Required technical |
| Adversarial | 15 | Required technical |
| Differential | 10 | Required technical |
| Axiom audit | 10 | Required technical |
| Human governance authorization | 15 | Optional release certification |
| **Total** | **100** | |

All seven technical gates are critical for a technical pass. Passing them yields 85/100 and `EligibleForGovernance`. A valid, trusted, exact-commit, exact-manifest human signature raises the result to 100/100 and `Certified`. Certification is not required for ordinary development PRs.

## Eventuality response policy

| Event | Response |
|---|---|
| HEAD changes | Invalidate all evidence and restart |
| Lean/test failure | Freeze technical promotion and diagnose |
| Parser disagreement | Preserve and minimize counterexample |
| Incomplete axiom audit | Block technical pass and complete audit |
| Missing artifact | Reproduce or retrieve; do not infer |
| Agent disagreement | Independent adjudication |
| Environment mismatch | Compare pinned environment |
| Repair changes assumptions | Require mathematical review |
| All technical gates pass | Mark EligibleForGovernance; optionally submit for human certification |
| Invalid/missing approval | Block certification only |
| No safe repair | Stop and escalate |

The orchestrator does not edit source, change theorem assumptions, merge PRs, or autonomously promote claims. A process exit code is evidence about a process only; it does not establish mathematical correctness, statement fidelity, semantic equivalence, or scientific truth.


## UEE coverage export

The assurance library exposes `uee_export::export_uee_coverage_v1` to produce a deterministic, read-only UEE coverage interchange snapshot from validated IMIA `EventCoverage` records.

The export preserves IMIA's six dimensions, source statuses, applicability decisions, exclusion reasons, implementation/test references, and tested commits. It does not mutate the event journal or evidence store, and it does not grant authority or change TECT-X state.

An IMIA `PASS` remains a host-reported pass; it is not upgraded to UEE `Verified` because this coverage record does not contain the exact evidence artifact digest. The UEE schema and fixture live in the companion Universal-Eventuality-Engineering repository.
