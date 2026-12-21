# Scientific dependency impact (IMIA 2.3)

Model explicit dependencies as directed edges from prerequisite to dependent.
Nodes are opaque identifiers; callers supply the graph and changed nodes.
For example:

```python
from imia.dependency_impact import DependencyGraph

graph = DependencyGraph(["source", "claim-a", "claim-b"],
                        [("source", "claim-a"), ("claim-a", "claim-b")])
assert graph.impact(["source"]) == {
    "changed": ["source"], "affected": ["claim-a", "claim-b"]}
```

`reopen_dependents` accepts a controller and a node-to-claim-ID mapping.
It reopens supported or reproduced downstream claims for review, leaving
other statuses unchanged. Changed nodes themselves are excluded from the
downstream set; handle their own review separately. Cycles terminate using
a visited set. Results are sorted for deterministic reporting.

The caller must supply the graph, identify changed nodes (for example from
an integrity audit), and retain the resulting controller history. The graph
does not infer dependencies, authenticate evidence, or decide whether a
claim is false. Missing edges can omit affected claims. The controller is
mutated in memory; persistence and concurrent coordination are caller
responsibilities. No automatic cross-audit synchronization is implemented.

Run `pytest` in the project environment.
