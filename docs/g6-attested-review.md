# G6 attested review gate

The gate evaluates an original candidate execution record, a replay record and an execution statement. It checks record integrity, accepted status, successful exit, candidate identity, proposition identity, matching nonempty axiom report lines, and the attestation and evidence policy. The statement must bind the replay record digest. The caller supplies independently reviewed identity digests, policy and an authentication callback.

Eligibility means only that the supplied evidence passed these checks. The gate never promotes a claim or assesses mathematical proof validity. Identity digest covers the candidate, specification, target claim, theorem name, proposition and source path/hash; theorem digest covers the proposition's UTF-8 bytes. The caller must derive expected digests from trusted reviewed material, not from the untrusted submission.

This adapter does not run Lean or extract assumptions. It does not establish that the replay happened on independent infrastructure or that the declared assumption graph matches the actual proof. The authentication callback must be implemented and controlled by the caller. Tests use a stub. Matching axiom report lines are not a proof of semantic correspondence. A trusted extraction and attestation pipeline and independent mathematical review remain necessary.
