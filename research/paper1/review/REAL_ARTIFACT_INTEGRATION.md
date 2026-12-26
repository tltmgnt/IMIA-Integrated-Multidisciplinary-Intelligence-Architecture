# Real Clay artifact review integration

This workflow connects a successful Official Clay PDF ingestion run to
independent-review artifact checks. It downloads the exact
official-clay-millennium-pdfs artifact from that completed run and checks
all six content-addressed PDF files against both the ingestion manifest and
the repository's official source register.

## Automated checks

- Exactly six unique Clay problem records are present.
- Each source URL and final transport URL match the official source register.
- Each manifest SHA-256, byte count, storage URI, and storage path agree.
- The actual downloaded PDF bytes are re-hashed and checked for a PDF signature.
- The existing Rust receipt verifier's unit tests run.
- The Rust CLI is required to reject an incomplete/tampered receipt.

The workflow deliberately does not synthesize a human reviewer, signature,
review decision, or receipt. The six campaign review receipts remain pending.
A real receipt can be checked with the Rust CLI only after a qualified
independent reviewer supplies the required evidence and the repository
contains the ingested manifest and content-addressed PDF files.

## Assurance boundary

A passing result establishes source-register binding and byte integrity for
the downloaded artifact bundle, plus the listed software tests. It does not
establish transcription accuracy, reviewer identity, mathematical validity,
proof validity, or resolution of any Millennium Prize Problem.
