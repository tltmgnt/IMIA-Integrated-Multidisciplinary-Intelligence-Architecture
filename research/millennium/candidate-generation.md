# Candidate intake and evaluation

The candidate builder converts explicitly supplied draft lemma statements into
proposed review records, linked to their problem's draft strategy root. IDs
are deterministic hashes of problem identity and statement. It checks source
digest agreement and rejects duplicates. The build script checks the graph's
draft artifact digest before processing.

Run `python scripts/build_millennium_candidates.py` after generating drafts
and strategy graphs. Output is a JSON artifact with candidates and mechanical
review metadata. Evidence counts are not proof checks. This is not an automatic
mathematical discovery engine: the default draft specifications have no lemmas,
so the default output contains zero candidates. Independent source review,
lemma derivation and formal verification remain necessary.
