# Structural obligation frontier

`analyze_frontier(items, root)` validates the registry and returns the
reachable obligations grouped by dependency depth, with leaves first.
Depth is measured in edges along the longest path to a leaf. Shared
dependencies appear once; unrelated obligations are excluded.

This is a read-only planning view. A layer is not evidence of proof,
permission to advance, or an assessment of semantic correctness. All
obligation states and evidence remain unchanged. Existing review and
verification gates must still be applied separately.

Run: `python -m unittest discover -s tests -p test_obligation_frontier.py -v`.
