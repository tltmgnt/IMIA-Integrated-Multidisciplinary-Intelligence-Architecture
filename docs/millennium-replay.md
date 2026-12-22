# Millennium finite replay integration

After building the candidate ledger, run
`python scripts/build_millennium_replay.py`. Supply `--manifests PATH` to
read a JSON list of explicit manifests. Each manifest has candidate_id,
predicate, values (integers), and limit. The candidate ID must exist in the
ledger and may occur only once. The default has no manifests: the report
lists unchecked candidates rather than claiming success.

The report includes content-addressed evidence and replay comparisons.
The only registered predicate is a toy integer-square example. A matching
replay does not establish that a predicate represents a candidate or that a
mathematical statement is true. No candidate status is promoted. The report
is not a proof certificate. See replayable-checks.md for limitations.
