# IMIA M36 — Autonomous Evidence Registry Integration & Dependency Revalidation Ω

## Objective
Connect M35 campaign assurance to repository-native evidence and proof-dependency infrastructure. M36 resolves evidence references against registered records, retains complete campaign execution and reproduction payloads, validates content digests, links campaign records to proof claims, and computes downstream claim revalidation when supporting evidence changes.

## Implemented contract
- Evidence references resolve only when an EvidenceRecord has been registered and passes its native validation.
- Campaign records retain problem, claim, timestamps, method, implementation, operator, environment, configuration, output, output digest, evidence IDs, reproduction payload, and formal proof artifact references.
- Reproduction validation recomputes the digest from the retained payload, compares it to the primary output, and requires distinct declared implementation, operator, and environment identifiers.
- Campaign evidence must also be attached to the referenced ProofRegistry claim.
- Formal proof artifact IDs must resolve to a registered formal-check record for the same claim.
- Evidence change-impact analysis identifies campaign roots and downstream claims, returning a proposed registry with affected SUPPORTED or REPRODUCED claims moved to UNDER_REVIEW.
- Revalidation is read-only by default; callers explicitly persist the returned snapshot.

## Six-campaign integration
The integration suite exercises Riemann Hypothesis, Navier–Stokes, Yang–Mills mass gap, Hodge conjecture, Birch–Swinnerton-Dyer, and P vs NP. Fixtures test registry behavior only; they are not new experiments, target-theorem evidence, or discoveries.

## Invalidation semantics
Proof dependency edges run from prerequisite to dependent. When evidence used by a campaign changes, M36 finds the campaign claim, traverses dependent claims, and proposes reopening affected supported/reproduced claims. Reopening requires reassessment; it does not mean the claim is false.

## Integrity and scientific boundaries
SHA-256 digests detect content changes relative to retained payloads. They do not authenticate sources, prove independent execution, establish correctness, or establish that evidence entails a theorem. Declared differences in operator, implementation, and environment are metadata gates, not cryptographic proof of independence. The registry is currently an in-memory object with deterministic serialization; durable storage, transactional concurrency, signatures, access control, and trusted execution remain deployment responsibilities.

No workflow in M36 promotes a theorem, changes a scientific claim state in place, or treats a surrogate result as target evidence.

## Acceptance criteria
1. Unknown evidence references fail closed.
2. Evidence records pass native schema validation.
3. Campaign outputs and reproduction payloads are retained and rehashed.
4. Reproduction matches the primary output and has distinct declared implementation, operator, and environment identifiers.
5. Campaign evidence is linked to an existing proof claim.
6. Formal proof references resolve to a formal-check record for that claim.
7. Evidence changes produce deterministic downstream revalidation reports.
8. Unrelated claims remain unchanged in the proposed registry.
9. All six campaign identifiers are exercised by integration tests.
10. No theorem acceptance or solution claim is generated.

## Validation status
Tests are authored in tests/test_campaign_evidence_registry.py. Actual pytest execution and GitHub Actions results must be checked on the pull request before this milestone is described as CI-verified.