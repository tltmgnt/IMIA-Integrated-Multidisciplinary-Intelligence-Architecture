# M48 — Lean-native selected proof graph

M48 extracts direct syntactic constant references from the elaborated bodies
of selected theorem, definition and opaque declarations. The reviewed source
must import Lean, be inside a Lake project, and match the M41 specification
manifest. The selected names must include the reviewed root.

Use `imia.lean_proof_graph.extract_graph` with a trusted reviewed source,
project directory, approved specification and list of fully qualified names.
The audit is appended to a temporary copy; the source and audit hashes are
recorded in the returned evidence. The audit uses Lean expression traversal,
not proof-text matching. Only selected-to-selected edges are returned.

## Limits and review
* This is not the complete transitive dependency graph. It excludes references
  outside the selected set, declaration types, and implicit dependencies of
  imported declarations. Selection and elaboration may affect the result.
* This is not a proof of logical necessity, nor an axiom audit. M46 remains
  responsible for its separate verification gate; M47 experiments require
  independently reviewed variants. No automatic claim promotion occurs.
* Source must be trusted and reviewed. Lean execution is not sandboxed.
  The output protocol is not an authentication mechanism against malicious
  source. The reviewer must check the source, imports and execution environment.
* Synthetic protocol tests do not establish that the Lean audit compiles.
  Run the audit against a reviewed Lean fixture in the actual project and
  inspect its output before accepting this milestone. Compare selected edges
  against M47's caller-declared graph; discrepancies require review.
