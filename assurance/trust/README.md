# Governance approver trust anchors

The governance verifier accepts only Ed25519 keys explicitly listed as active in `../governance-approvers.tsv`. Each key ID maps to `governance-approvers/<key_id>.pem`.

Registry format (four tab-separated fields): `key_id<TAB>approver_id<TAB>role<TAB>status`. Status must be `active`. Use a unique key ID and identity. Additions, role changes, and revocations require a reviewed repository change protected by the project's normal branch rules.

No approver keys are pre-authorized by this initial implementation. Until an authorized public key and active registry row are added through review, the governance verifier intentionally refuses all approvals. Never commit private keys.
