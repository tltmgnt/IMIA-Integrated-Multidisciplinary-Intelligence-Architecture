# Semantic review registry

ReviewRegistry stores statement-bound reviews in an append-only history and saves and loads versioned JSON snapshots. Each append returns a record index. Supersession must reference an existing active record for the same obligation. Historical records remain in the snapshot.

Assess against the current original and formal structures. MISSING, STALE, CONFLICT, REJECTED and INCONCLUSIVE block the semantic gate. ACCEPTED passes only when active reviews agree and none is stale. Supersede obsolete records explicitly.

The gate is a semantic review judgment, not proof verification: proof_validity remains NOT_ASSESSED. This is a standalone registry API; automatic integration with the proof-obligation registry and formal proof assessment is a subsequent milestone. JSON snapshots are not transactional or authenticated storage. Reviewer identity is recorded, not independently verified.
