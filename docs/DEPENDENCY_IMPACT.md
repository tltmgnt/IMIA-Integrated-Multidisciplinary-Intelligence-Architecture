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


## M32 — Component dependency and interface contracts

The existing `DependencyGraph` remains the shared prerequisite-to-dependent
graph. It now provides a deterministic `topological_order()` for execution
planning. Cycles remain permitted for impact traversal (which uses visited
tracking), but topological ordering rejects cyclic graphs rather than inventing
an execution order.

The additive interface layer consists of:

- `InterfaceContract(interface_id, version)`;
- `ComponentContract(component_id, provides, requires)`;
- `InterfaceBinding(consumer, provider, interface_id, version)`;
- `analyze_interface_compatibility(components, bindings)`.

The analyzer checks unique component identities, nonempty interface identities
and versions, exact provider/consumer interface and version agreement, one
binding per consumer/interface, complete requirement binding, known endpoints,
self-dependency rejection, and acyclic dependency ordering. Its output is
deterministically sorted and uses the schema
`imia.component-interface-compatibility.v1`.

A `COMPATIBLE` result means only that the supplied declarations are
structurally consistent under exact-version matching and have an acyclic
provider-to-consumer order. It does NOT establish semantic compatibility,
runtime behavior, implementation correctness, dependency security, artifact
authenticity, or safe operation. Those require separate contract tests,
runtime evidence, supply-chain review, and policy authorization.

The analyzer is caller-fed: it does not discover components, inspect package
manifests, infer interfaces, or synchronize automatically with Lean/E14
dependency exports. Adapters must preserve the provenance and scope of their
source inventories before their data is supplied here.

### Focused regression coverage

The dependency-impact tests cover deterministic ordering, cycle rejection for
ordering while retaining cycle-safe impact traversal, exact interface matches,
missing providers, version drift, duplicate bindings, unknown endpoints,
duplicate component IDs, invalid interface identifiers, and cyclic component
dependencies.

Run:

```bash
pytest tests/test_dependency_impact.py
ruff check src/imia/dependency_impact.py tests/test_dependency_impact.py
```

Record actual command output and exact tested commit before claiming validation.
