# IMIA 2.0: persistent assessment audit

The single-claim audit bundle preserves evidence records, explicit assessments,
review decision and rationale, computed assessment and TECT-X event history.
Use `build_audit` to construct a bundle and fresh controller, `save_audit` to
write JSON, and `load_audit` to reconstruct and compare the complete bundle.
`replay_audit` rejects inconsistent derived results and invalid transitions.

This is a single-writer, local prototype. Replay checks internal consistency,
not authenticity: an attacker can rewrite inputs and recompute a consistent
bundle. Evidence digests cover metadata, not source bytes. Reviewer identity
is caller supplied; no signatures, trusted timestamps, access controls or
independent scientific reproduction are provided. Store the bundle securely.

Run `pytest tests/test_assessment_audit.py` and the full suite before merge.
