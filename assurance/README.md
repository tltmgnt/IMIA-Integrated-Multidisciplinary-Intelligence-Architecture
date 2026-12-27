# IMIA Ω∞ Assurance Orchestrator v2

The Rust controller runs seven technical gates against one exact commit. Certification is a separate, fail-closed two-stage decision:

1. All seven technical gates must pass with retained evidence.
2. A human approver whose Ed25519 public key, identity, and role are active in the repository trust registry must sign an approval bound to the exact commit and SHA-256 digest of the evidence manifest.

A successful technical run is only **EligibleForGovernance** (85/100), not Certified. The governance gate cannot be supplied as a command in the TSV, cannot be self-recorded through the assessment API, and cannot be passed by setting an `independent=true` flag. The verifier checks the detached signature with OpenSSL and the trust registry. The approver must be distinct from clean-room, adversarial, and differential evidence agents.

## Build and test

```bash
cargo test --manifest-path assurance/Cargo.toml --locked
cargo run --manifest-path assurance/Cargo.toml --locked -- plan
```

OpenSSL 3 (or a compatible OpenSSL supporting Ed25519 `pkeyutl -rawin`) must be installed for signed governance verification.

## Run

Configure exactly seven technical gates in a local `gates.tsv`; do not add a governance command. Each non-comment row has six tab-separated fields: gate ID, agent identity, working directory relative to repository root, executable, semicolon-separated arguments, and independent flag.

```bash
cargo run --manifest-path assurance/Cargo.toml --locked -- run \
  /path/to/checkout FULL_40_CHAR_SHA \
  /path/to/gates.tsv /path/to/assurance-report.json \
  /path/to/approval.tsv /path/to/evidence-manifest.json
```

The runner checks the checkout HEAD before executing any gate. It records command output in per-gate evidence logs. A failed technical gate prevents governance promotion. If all seven pass, the signed approval is verified; missing, malformed, stale, untrusted, tampered, or invalid signatures fail closed.

## Human approval trust model

The trust anchor is read from the common ancestor (Git merge base) of the target commit and locally fetched protected `origin/main`, never from the candidate working tree. Run `git fetch origin main` before verification. The verifier loads the registry and PEM key with `git show` from that trusted snapshot. This prevents a pull request from adding a key and using it to authorize itself. A key/role change must first be reviewed and merged to protected `main`; then rebase the target branch so the new key is in its trusted merge base.\n\nThe trust anchor files are:
- `assurance/trust/governance-approvers.tsv`: tab-separated `key_id, approver_id, role, status` records.
- `assurance/trust/governance-approvers/<key_id>.pem`: the corresponding trusted Ed25519 public key.

Only entries explicitly marked `active` are accepted. Add or revoke approvers through a separately reviewed repository change subject to branch protection. The public key is not secret. The private signing key must remain with the authorized human approver and must never be committed or placed in CI secrets for this local approval workflow.

### Create a signing key (approver, once)

```bash
openssl genpkey -algorithm ED25519 -out approver-private.pem
openssl pkey -in approver-private.pem -pubout -out approver-public.pem
```

Have the repository trust maintainers review and add the public key under a unique key ID, plus one active registry row. Example registry row (replace all values):
```text
reviewer-2026-01<TAB>human-reviewer-id<TAB>independent-reviewer<TAB>active
```
The PEM must be committed as `assurance/trust/governance-approvers/reviewer-2026-01.pem`. Never commit the private key.

### Prepare and sign an approval

The approval record is a UTF-8 key/value file with exactly these fields:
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
The verifier reconstructs the payload from the approval record, hashes the supplied manifest itself, checks the key/identity/role against the trusted registry, and verifies the detached Ed25519 signature. The signature path must be repository-relative and cannot traverse parent directories.

## Decisions and weights

| Gate | Weight |
|---|---:|
| Repository identity | 10 |
| Clean-room reproduction | 15 |
| Lean formal | 15 |
| Rust validation | 10 |
| Adversarial | 15 |
| Differential | 10 |
| Axiom audit | 10 |
| Human governance authorization | 15 |
| **Total** | **100** |

All gates are critical. Seven technical gates passing yields 85/100 and `EligibleForGovernance`. Only a valid, trusted, exact-commit, exact-manifest human signature can yield 100/100 and `Certified`. This is an authorization record, not proof of mathematical truth. Independent reviewers must still assess the underlying evidence and claims.

## Eventuality response policy

| Event | Response |
|---|---|
| HEAD changes | Invalidate all evidence and restart |
| Lean/test failure | Freeze promotion and diagnose |
| Parser disagreement | Preserve and minimize counterexample |
| Incomplete axiom audit | Block and complete audit |
| Missing artifact | Reproduce or retrieve; do not infer |
| Agent disagreement | Independent adjudication |
| Environment mismatch | Compare pinned environment |
| Repair changes assumptions | Require mathematical review |
| All technical gates pass | Submit evidence to human governance |
| Invalid/missing approval | Block certification |
| No safe repair | Stop and escalate |

The orchestrator does not edit source, change theorem assumptions, merge PRs, or autonomously promote claims. A process exit code is evidence about a process only; it does not establish mathematical correctness, statement fidelity, semantic equivalence, or scientific truth.
