# Candidate lemma review ledger

The ledger links candidate statements to draft strategy nodes. It records review
status, evidence references and counterexample references; references are not
verified proof certificates. Only PROPOSED, UNDER_REVIEW, REJECTED and
INCONCLUSIVE are accepted. Rejection requires a counterexample reference;
its mathematical validity still requires review.

Run `python scripts/build_millennium_lemma_ledger.py` after generating strategy
graphs. Supply `--candidates path.json` for a JSON array of records with
candidate_id, problem_id, statement, strategy_node and optional status, evidence
and counterexamples. Candidate IDs must be unique within a problem.

The default ledger is empty of candidates. It does not generate mathematical
lemmas or establish any Millennium problem. Source-linked statement review,
actual candidate derivation, independent verification and proof checking remain
separate work.
