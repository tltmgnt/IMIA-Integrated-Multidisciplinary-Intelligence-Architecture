# G6 recursive dependency collection

The collector traverses a caller-supplied export provider starting at a named
Lean declaration. It deduplicates visited names, bounds collection by
max_nodes, records failures and unresolved nodes, and analyzes cycles and
unavailable values. A complete graph means only that the supplied exports
closed under the recorded dependency relation.

`collect(root, export, max_nodes=1000)` expects the provider to return the
JSON portion of a direct dependency export. The provider must execute Lean
against the intended project and authenticate its output. The collector does
not itself invoke Lean, verify source identity, or establish completeness of
Lean's dependency extraction.

`bind_candidate(record, graph)` checks candidate record integrity, accepted
execution status, theorem name and graph digest, and replays the graph
analysis. It produces a content-addressed binding. It does not authenticate
the graph's origin, establish that the graph came from the candidate's exact
execution, or promote a proof. Digests are not signatures. Incomplete graphs
may be bound for review; inspect the graph's completeness separately.

## Next integration gate

Run the Lean exporter in the same pinned project and execution as the
candidate, capture authenticated execution evidence, and bind the graph to
that evidence before any review decision. Test against actual Lean output,
including opaque declarations and missing values. No proof validity or
Millennium Problem resolution is asserted.
