# Tree-Decomposition Certificate Format v1

Status: **proposed interchange format** for external generators and the IMIA Rust
verifier. This document specifies a serialization contract; it does not claim
that a JSON parser, command-line interface, generator, or end-to-end pipeline is
already implemented.

## 1. Verification claim

A certificate accepted against the independently reconstructed input graph
establishes that the supplied bags form a tree decomposition and that its
reported width is an upper bound on that graph's treewidth:

\[
\operatorname{tw}(G) \leq \max_i |B_i|-1.
\]

Acceptance does **not** establish that the width is optimal, compute exact
treewidth, establish SAT solver performance, or prove P = NP / P \u2260 NP.
The generator is untrusted; the checker is the verification boundary.

The crate's existing convention reports width 0 for an empty graph represented
by one or more empty bags whose bag-index graph is a tree. For nonempty graphs,
width is the maximum bag size minus one.

## 2. JSON envelope

A v1 certificate is one UTF-8 JSON object with these required fields:

| Field | Type | Meaning |
|---|---|---|
| `format` | string | Exactly `imia-tree-decomposition-v1`. |
| `graph` | object | Identity and canonical adjacency snapshot of the graph being certified. |
| `decomposition` | object | Bags, bag-tree edges, and declared width. |
| `provenance` | object or null | Optional generator/tool metadata; never trusted as proof. |

### Graph object

| Field | Type | Meaning |
|---|---|---|
| `kind` | string | `primal`, `dual`, `incidence`, or `custom`. |
| `vertex_count` | nonnegative integer | Number of graph vertices. |
| `adjacency` | array of arrays of nonnegative integers | One neighbor list per vertex. |
| `source_dimacs_sha256` | 64-character lowercase hex string or null | SHA-256 of the exact DIMACS input bytes, when derived from CNF. |
| `graph_sha256` | 64-character lowercase hex string | Digest of the canonical graph representation defined below. |

The adjacency array length must equal `vertex_count`. Each neighbor list
contains strictly increasing, in-range vertex IDs, with no self-loops. Every
edge must be symmetric. These conditions encode a finite undirected simple
graph. For the three CNF graph kinds, vertex numbering follows
`rust/imia-cnf/src/structural.rs`: primal variables [0,n), dual clauses
[0,m), and incidence variables [0,n) followed by clauses [n,n+m).

### Decomposition object

| Field | Type | Meaning |
|---|---|---|
| `bags` | array of arrays of nonnegative integers | Bag i contains graph vertex IDs. |
| `tree_edges` | array of two-element integer arrays | Undirected edges between bag indices. |
| `width` | nonnegative integer | Claimed width; must equal the checker's computed width. |

Bag vertices must be unique and in range. Bag indices are the positions in
`bags`. Tree edges are undirected; normalize each pair to (min,max) for
duplicate detection. The checker must reject self-loops, duplicate edges,
out-of-range indices, disconnected bag graphs, and any bag graph that is not
a tree. The standard tree-decomposition vertex coverage, edge coverage, and
running-intersection conditions must also hold.

### Provenance object

Recommended optional fields are `tool`, `tool_version`, `command`,
`started_at_utc`, and `notes`. These are descriptive metadata only. They
must not affect acceptance.

## 3. Canonical graph digest

To make `graph_sha256` reproducible, hash the UTF-8 bytes of this exact
canonical text (no trailing newline):

```text
IMIA-GRAPH-V1\n
<vertex_count>\n
<neighbor_0 comma-separated>\n
...
<neighbor_(n-1) comma-separated>
```

The displayed block illustrates line boundaries: the actual byte stream has
one newline after the header and after each count/neighbor-list line, except
after the final neighbor-list line. Empty neighbor lists are empty lines. For a
zero-vertex graph the stream is `IMIA-GRAPH-V1\n0`.

This digest identifies the graph snapshot, not the source formula. A verifier
used in a CNF experiment must independently reconstruct the requested graph
kind from the DIMACS input and compare the canonical graph digest and source
hash before accepting the decomposition. It must not trust a graph supplied
only by the certificate producer.

## 4. Valid example

Input DIMACS (three variables, two clauses):

```text
p cnf 3 2
1 2 0
-2 3 0
```

Its primal graph is the path 0--1--2. A valid certificate body is:

```json
{
  "format": "imia-tree-decomposition-v1",
  "graph": {
    "kind": "primal",
    "vertex_count": 3,
    "adjacency": [[1], [0, 2], [1]],
    "source_dimacs_sha256": null,
    "graph_sha256": "<64 lowercase hex characters computed from canonical graph text>"
  },
  "decomposition": {
    "bags": [[0, 1], [1, 2]],
    "tree_edges": [[0, 1]],
    "width": 1
  },
  "provenance": {
    "tool": "example-generator",
    "tool_version": "0.1",
    "command": "example invocation"
  }
}
```

The digest placeholder is intentionally not a valid digest. A production
certificate must contain the actual SHA-256 value; the example is a structural
illustration, not a ready-to-verify fixture. The Rust verifier's expected result
for this graph and decomposition is width 1.

## 5. Negative fixture

For the same path graph, this decomposition is invalid because neither bag
contains edge (0,1) or (1,2):

```json
{
  "bags": [[0], [1], [2]],
  "tree_edges": [[0, 1], [1, 2]],
  "width": 0
}
```

A checker must reject it for uncovered graph edges. A negative fixture should
record the expected rejection category, not depend on exact error wording.

## 6. Acceptance sequence

An implementation of this format should perform these steps in order:

1. Parse JSON strictly; reject missing, duplicate, unknown-version, wrongly
   typed, or out-of-range fields. Reject integer overflow rather than truncate.
2. Load the exact DIMACS bytes and verify `source_dimacs_sha256` when present.
3. Parse the CNF and independently construct the graph selected by `kind`.
4. Recompute the canonical graph digest and compare it with
   `graph_sha256`; compare the certificate graph snapshot to the reconstructed
   graph rather than treating it as authoritative.
5. Convert bags and tree edges into the Rust `TreeDecomposition` type.
6. Call `verify_tree_decomposition` against the reconstructed graph.
7. Compare the returned width with the declared `decomposition.width`.
8. Emit an auditable result containing input hashes, graph kind and counts,
   computed width, verifier version, and pass/reject status.

A result should distinguish `accepted_upper_bound` from `rejected`. It must
not use labels such as `optimal_treewidth` unless an independent optimality
certificate and checker are later specified.

## 7. Reproducibility record

For each experiment, preserve the original DIMACS bytes, certificate bytes,
SHA-256 digests, graph kind, generator name/version/command, checker commit,
computed width, elapsed verification time, and process exit status. Record
generator runtime separately from checker runtime. Never infer that the
decomposition generator is efficient from a fast certificate check.

## 8. Implementation status and follow-up

The existing Rust library verifies an in-memory `SimpleGraph` and
`TreeDecomposition`; it does not yet parse this JSON envelope, compute the
specified SHA-256 digest, bind a certificate to a DIMACS source, or emit the
proposed JSON evidence record. Those are subsequent implementation tasks.
The current Rust tests are executable checks; a Lean refinement theorem for
this verifier remains a separate formalization task.
