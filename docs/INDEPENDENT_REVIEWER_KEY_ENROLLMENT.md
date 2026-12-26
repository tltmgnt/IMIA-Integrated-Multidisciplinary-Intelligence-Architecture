# Independent reviewer Ed25519 key enrollment and lifecycle

## Status and scope

The Rust verifier in `rust/independent_review` accepts a signature only when the
public key is present in
`research/paper1/review/trusted-reviewer-keys.json`, the entry is `ACTIVE`,
the enrolled reviewer name exactly matches `reviewer.full_name`, the
SHA-256 fingerprint matches `reviewer.signing_key_id`, the evidence path is
safe, the evidence digest matches, and Ed25519 verifies over the exact evidence
file bytes.

The registry intentionally starts empty. Do not add example, generated,
placeholder, maintainer, or synthetic reviewer identities to make CI green.
Until a real reviewer completes enrollment, the correct operational state is
**no authenticated reviewer receipts accepted**.

A successful check establishes control of an enrolled private key and
integrity of the signed evidence bytes. It does not independently establish
real-world identity, expertise, independence, absence of conflicts, trusted
time, correctness of the review, or mathematical truth. The current signature
covers the exact evidence artifact bytes; it does not sign every field in the
JSON receipt. Treat the receipt's identity, conflict, scope, decision, and
timestamp fields as governance attestations that require separate review.

## 1. Reviewer key generation (reviewer-controlled device)

The reviewer generates and retains their own private key. Use a dedicated
workstation or hardware-backed secret store; do not send the private key to
repository maintainers.

Example using OpenSSL 3:

```sh
umask 077
openssl genpkey -algorithm ED25519 -out reviewer-ed25519-private.pem
openssl pkey -in reviewer-ed25519-private.pem -pubout -out reviewer-ed25519-public.pem
openssl pkey -pubin -in reviewer-ed25519-public.pem -outform DER -out reviewer-ed25519-public.der
# Ed25519 SubjectPublicKeyInfo DER ends with the 32-byte raw public key.
tail -c 32 reviewer-ed25519-public.der > reviewer-ed25519-public.raw
xxd -p -c 256 reviewer-ed25519-public.raw
sha256sum reviewer-ed25519-public.raw
```

The 64-character lowercase SHA-256 digest of the 32-byte raw public key is the
`signing_key_id`. Confirm that the raw key is exactly 32 bytes. Keep the
private PEM outside the repository and back it up under the reviewer's own
security policy. Never commit it, upload it to an issue/PR, or include it in a
receipt or evidence bundle.

## 2. Independent identity and conflict vetting

Before enrollment, a maintainer who is not the reviewer must record and verify:

1. Legal/professional identity through an independently obtained institutional
   or professional channel (not merely the email or key supplied in the PR).
2. Affiliation and relevant subject-matter expertise, including the basis for
   the assessment.
3. Independence from the transcription author, first-pass auditor, campaign
   authors, and other parties whose work is under review.
4. A written conflict-of-interest disclosure and its disposition.
5. The reviewer's control of the public key, confirmed through a challenge
   signed by the corresponding private key and verified out-of-band.
6. The exact permitted scope and effective date of enrollment.

Retain the vetting record in the organization's controlled records system,
not as secrets in Git. Record a non-sensitive reference/identifier and
approval decision in the maintainer's enrollment record. Require two-person
approval for production trust-root changes where practical. A GitHub account,
commit signature, institutional email, or valid Ed25519 signature alone is
not sufficient identity vetting.

## 3. Registry enrollment

A maintainer-approved registry entry has this shape:

```json
{
  "key_id": "<sha256-of-32-byte-raw-public-key>",
  "reviewer_full_name": "<verified-reviewer-name>",
  "public_key_hex": "<64-lowercase-hex-characters>",
  "status": "ACTIVE"
}
```

Add the entry to the `keys` array in
`research/paper1/review/trusted-reviewer-keys.json` through a reviewed pull
request. Verify independently that:

- `key_id == SHA256(raw_public_key_bytes)`;
- `public_key_hex` decodes to exactly 32 bytes;
- the full name exactly matches the reviewer name used in receipts;
- the identity, expertise, independence, and conflict vetting is complete;
- the enrollment approval record is retained outside the repository; and
- no private-key material appears in the diff, repository history, CI logs,
  issue comments, or artifacts.

The registry is a trust root. Require code-owner/maintainer review and protected
branch checks for every modification. Do not allow a receipt submitter to add
or modify their own trusted registry entry in the same change as their receipt.

## 4. Sign and submit evidence

Create the evidence artifact first and freeze its exact bytes. The signature is
over those bytes (not a reserialized JSON object):

```sh
openssl pkeyutl -sign -rawin \
  -inkey reviewer-ed25519-private.pem \
  -in path/to/review-evidence.md \
  -out review-evidence.sig
xxd -p -c 256 review-evidence.sig
sha256sum path/to/review-evidence.md
```

Place the evidence artifact and receipt in the repository's designated review
submission paths. The receipt must carry the exact evidence path, lowercase
SHA-256 digest, `signature_algorithm: "Ed25519"`, 128-character lowercase
signature hex, reviewer full name, and enrolled `signing_key_id`. Preserve
the required receipt schema and campaign/transcription bindings. Never put the
private key in the receipt.

Run locally from the repository root:

```sh
cargo test --manifest-path rust/independent_review/Cargo.toml
cargo run --manifest-path rust/independent_review/Cargo.toml \
  --bin verify-review-signature -- . path/to/receipt.json
```

A passing signature check is necessary but not sufficient for acceptance.
Review the source comparison, reviewer qualifications, conflicts, evidence
scope, and limitations independently. Do not infer mathematical correctness
from a valid signature or successful software tests.

## 5. Rotation, revocation, and compromise

- **Routine rotation:** enroll and approve the new public key first; verify
  proof of possession; then update the reviewer's future receipts to the new
  fingerprint. Retain the old public key and its historical enrollment record.
- **Revocation:** change the compromised or retired entry's status from
  `ACTIVE` to `REVOKED` in a reviewed registry change. The current verifier
  rejects non-`ACTIVE` entries. Do not delete historical entries or reuse
  their key IDs.
- **Compromise response:** suspend acceptance immediately, revoke the key,
  preserve incident evidence, identify receipts signed during the suspected
  compromise window, and require re-review/re-signing under a newly vetted key.
- **Identity or affiliation change:** reassess identity, scope, and conflicts;
  do not silently edit the name on an existing key entry.
- **Historical interpretation:** this verifier evaluates a key's current
  registry status. It does not implement trusted-time or historical
  revocation-at-signing-time semantics. Therefore revocation may cause an old
  receipt to fail current verification. Preserve dated external enrollment and
  revocation records; do not claim the current tool can determine whether a
  signature predated compromise.

## 6. Release and acceptance gates

A reviewer-authentication release is operational only when all of the
following are evidenced:

- at least one real reviewer has completed independent identity, expertise,
  independence, and conflict vetting;
- the reviewer has demonstrated proof of possession without disclosing the
  private key;
- the approved public key is enrolled through a protected, reviewed change;
- an actual reviewer-signed evidence artifact passes the verifier in CI;
- modified evidence, unknown keys, inactive/revoked keys, mismatched reviewer
  names, malformed keys/signatures, and unsafe paths are rejected;
- key rotation and revocation procedures have been rehearsed; and
- governance records are retained outside the repository.

Until those gates are met, publish this capability as **implemented and
CI-tested, with trusted reviewer enrollment pending**. Do not claim production
operation or independent expert validation.

## 7. Security limitations and future hardening

The current format signs the evidence artifact bytes, not the entire receipt
envelope. A future version should define a versioned, deterministic receipt
payload (including campaign, reviewer identity/key ID, evidence digest, review
decision, scope, and relevant provenance) and sign that canonical payload.
It should also specify trusted-time semantics, historical verification,
revocation effective times, registry authorization, and independent
cross-implementation test vectors before changing the accepted signature
format. Such a change requires a versioned schema/protocol migration; do not
silently reinterpret existing signatures.

## 8. Version 2 canonical signed receipt envelope

New receipts should use the versioned envelope defined by
`research/paper1/review/signed-review-receipt-v2.schema.json`. The envelope
separates the complete signed payload from the signature metadata:

```json
{
  "schema": "imia.signed_independent_statement_review_receipt.v2",
  "payload": {
    "campaign_id": "P1-RH",
    "source_pdf": { "url": "<official-source-url>", "sha256": "<64-lowercase-hex>" },
    "transcription": { "path": "research/paper1/STATEMENT_FREEZE_AND_REVIEW.md", "git_commit": "<40-lowercase-hex>" },
    "reviewer": {
      "full_name": "<verified-reviewer-name>",
      "affiliation": "<verified-affiliation>",
      "expertise": "<review scope and expertise>",
      "conflict_of_interest": "<disclosure>",
      "independent_of_transcription_author": true,
      "independent_of_first_pass_auditor": true,
      "signing_key_id": "<64-lowercase-hex>"
    },
    "review": {
      "compared_line_by_line": true,
      "quantifiers_preserved": true,
      "hypotheses_preserved": true,
      "domain_and_normalization_preserved": true,
      "alternatives_and_exclusions_preserved": true,
      "corrections": []
    },
    "decision": "ACCEPT",
    "evidence_artifact": {
      "path": "evidence/review.md",
      "sha256": "<64-lowercase-hex>",
      "signed_at_utc": "2026-12-26T12:00:00Z",
      "signature_or_identity_verification": "<verification-record reference>"
    },
    "limitations": []
  },
  "signature": {
    "algorithm": "Ed25519",
    "key_id": "<same-key-id-as-payload-reviewer>",
    "signature_hex": "<128-lowercase-hex>"
  }
}
```

The V2 signature input is the byte concatenation of the ASCII domain separator
`IMIA-INDEPENDENT-REVIEW-RECEIPT-V2\0` and compact UTF-8 JSON serialization of
the complete `payload` object. The default Rust `serde_json::Value` map
representation orders object keys lexicographically; arrays retain their
order; strings use serde_json escaping. Floating-point values are forbidden
inside the signed payload. The outer envelope's whitespace and property order
are not signed; every payload field, including reviewer identity, campaign,
source/transcription bindings, review checklist, decision, evidence digest,
signing time, and limitations, is signed. The signature metadata is outside
the payload; its key ID must exactly equal the key ID inside the signed
reviewer object and resolve to an ACTIVE trusted registry entry.

Verify V2 or historical V1 receipts with the same CLI:

```sh
cargo run --manifest-path rust/independent_review/Cargo.toml \
  --bin verify-review-signature -- . path/to/receipt.json
```

V1 remains accepted for historical verification and is explicitly reported as
`LEGACY_V1_EVIDENCE_ONLY`; it does not authenticate the full receipt envelope.
Do not rewrite old V1 signatures as if they were V2. New submissions should
use V2. The V2 schema references the established V1 field contracts for
campaign, source, transcription, reviewer, and review content while moving
signature metadata to the outer envelope.

The canonicalization contract is intentionally a constrained JSON profile,
not a claim of full RFC 8785/JCS compatibility. Cross-language signers must
implement the documented profile and pass shared byte-for-byte test vectors
before they are trusted. The current implementation has Rust integration
tests for valid envelopes, mutation of signed fields, key-ID mismatch,
whitespace independence, and rejection of floating-point payloads.
