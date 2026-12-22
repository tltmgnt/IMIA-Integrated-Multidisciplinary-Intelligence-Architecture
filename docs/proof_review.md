# Independent proof review

`record_review` binds an asserted reviewer decision to the exact handoff digest. Decisions are ACCEPTED, REJECTED, or FURTHER_TESTING. Acceptance requires evidence references and no unresolved objections; other decisions require objections. Author and reviewer names must differ after normalization.

This is an in-memory record constructor, not a persistent registry. Names are not authenticated; independence and evidence are not verified. `review_applies` checks package integrity and digest binding only, not the validity of the review record. Acceptance is not mathematical proof. No proof status is advanced automatically.

Run `pytest tests/test_proof_review.py` to check the unit tests.
