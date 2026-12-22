# IMIA Milestone 208 — Institutional Trust Registry and Reviewer Federation

## Objective

Add an explicit institutional trust and multi-organization review policy layer for external mathematical authorization. The registry records organizations, reviewer qualifications, roles/scopes, and signing-key lifecycle metadata. Federation assessment counts only authenticated, qualified reviewers from distinct independent organizations.

## Components

- **OrganizationRecord:** organization identity, jurisdiction, active status, and independence declaration.
- **ReviewerRecord:** organization affiliation, credential reference, allowed roles/scopes, qualification interval, and suspension state.
- **SigningKeyRecord:** key identifier, algorithm, public-key digest, owner, validity interval, and ACTIVE/REVOKED/RETIRED lifecycle state. Rotation is represented by a new key referencing its predecessor.
- **RegistrySnapshot:** validates unique IDs, referential integrity, and key ownership.
- **RegistryEvent:** canonical digest-chained registry event with sequence and previous-event binding.
- **RegistryBackend:** deployment contract for durable reads and atomic compare-and-append. A production backend is not included.
- **ReviewerAuthorizationReceipt:** binds reviewer/organization/key, problem, exact package/evidence digests, role, scope, decision, time window, nonce, and signature.
- **FederationAssessment:** requires the configured minimum number of distinct independent organizations; any invalid or rejected receipt blocks acceptance.

## Security behavior

The federation verifier checks exact problem/package/evidence binding; organization status and independence; reviewer qualification, suspension, role, scope, and validity interval; key ownership, active status, and validity interval; receipt issue/expiry; injected signature verification; and injected nonce consumption. It fails closed on any invalid receipt or trust-service exception. Only accepted, authenticated receipts contribute to the independent-organization count.

## Deployment boundary

This is a policy and interface layer, not a deployed institutional identity service. Public-key cryptography, key custody, reviewer credential issuance, durable registry storage, atomic compare-and-append, durable replay protection, and external organization verification remain deployment responsibilities. The `independent` organization flag is registry data, not proof of real-world independence; it must be established by an external governance process. Event hashes are tamper-evident only when the registry head is protected outside the same mutable store.

## Proof-state invariants

Federation approval is a workflow authorization signal only. It does not prove a theorem, certify mathematical correctness, or solve any Millennium Problem. Proof validity remains `NOT_VERIFIED`; theorem resolution remains `NOT_ASSESSED`; claim state is not mutated.

## Tests

Twenty-nine synthetic tests cover organization separation, reviewer qualification, role/scope, key lifecycle, expiry, package binding, signatures, replay, registry integrity, atomic backend conflicts, Milestone 207 adapter compatibility, encoded signatures, and proof-state invariants. Test execution and CI must be reported separately.
