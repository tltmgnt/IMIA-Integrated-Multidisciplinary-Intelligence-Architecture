# M78 — Evidence-Backed Expert Review and Claim-State Controller Ω

## Purpose
M78 connects the M77 cross-campaign adjudication gate to the proof registry and a
hash-chained audit ledger. It records the review decision, reviewer label, review
digest, evidence-reference digest, gate digest, and the one permitted state change.

## Guarded transition
A decision is recorded only when M77 returns
`READY_FOR_EXPERT_ADJUDICATION`, the hypothesis ID resolves to a registered
`PROPOSED` claim, and every hypothesis evidence ID is already linked to that
claim. The returned registry is a copy. The only transition is
`PROPOSED -> UNDER_REVIEW`. This controller has no promotion operation for
`SUPPORTED` or `REPRODUCED`.

## Evidence freshness
`assess_evidence_currentness` compares the latest adjudication's canonical
evidence-reference digest with the currently supplied evidence IDs. A changed
set marks the previous review `STALE` and requires re-adjudication. It does not
infer that the claim is false. The current implementation fingerprints evidence
identifiers, not the underlying evidence bytes; callers must update/version IDs
when evidence content changes.

## Audit and identity limitations
The ledger is an append-only in-memory hash chain with explicit serialization
and verification. Editing, reordering, or deleting events is detectable when
the retained chain is checked. It is not durable storage until the caller
persists the serialized object, and it does not prevent a privileged actor from
replacing the entire ledger. SHA-256 digests are integrity fingerprints, not
digital signatures. Reviewer labels are not authenticated identities.

## Scientific boundary
A successful software gate means only that required review metadata and
reproduction metadata passed the configured checks. It does not establish
scientific independence, mathematical correctness, theorem proof, or expert
competence. Human/domain review remains necessary.
