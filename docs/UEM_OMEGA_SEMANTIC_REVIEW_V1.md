# UEM-Ω Semantic Review v1

## Purpose
This increment records evidence-gated human semantic review of noncanonical event candidates. It does not edit the canonical event catalog, allocate IDs, infer operational coverage, or issue a TECT-X acceptance.

## Review contract
A review requires an untampered REVIEW_REQUIRED intake candidate, an explicit reviewer identifier, a non-empty rationale, evidence references retaining every intake reference, an exact 40-character tested commit SHA, and explicit human-approval confirmation. Invalid or incomplete review requests fail closed.

Decisions are ACCEPT, REJECT, REVALIDATE, and ESCALATE. ACCEPT means only that a human reviewer approved a proposed mapping for a subsequent separately reviewed catalog change. This API does not accept a target event ID and never mutates the canonical catalog. Canonical ID allocation remains a separate governance action.

## Assurance boundaries
- Review records carry the candidate digest and their own SHA-256 integrity digest.
- SHA-256 detects modification; it is not a digital signature, identity proof, trusted timestamp, or authorization service.
- Reviewer identity and human-approval confirmation are caller-supplied assertions, not authenticated credentials. Production use requires trusted identity/authorization integration.
- coverage_status remains NOT_ASSESSED; no runtime coverage or semantic truth is claimed.
- Evidence references are identifiers only; this module does not fetch or authenticate referenced artifacts.
