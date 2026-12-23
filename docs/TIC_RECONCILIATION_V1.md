# TIC reconciliation schema v1

Schema identifier: imia.tic-reconciliation.v1.

The reconciler creates a deterministic, read-only consistency report across TIC findings, finding-to-claim links, research issues, registered evidence and proof claims.

It validates finding evidence references, claim-link references and finding digests, and issue references against the supplied registries. Claims with both SUPPORTS and CONTRADICTS links are surfaced as conflicts; competing interpretations are not resolved.

A previous snapshot enables dependency-digest comparison. Added, removed or changed evidence, findings and claims are reported. Claims linked to changed finding/evidence dependencies, plus downstream claims in the ProofRegistry dependency graph, are flagged for revalidation. This is an impact signal, not an automatic claim transition.

Invalid references or an unsupported prior snapshot make the report invalid. No claim or finding is mutated. Digests establish content identity only; they do not authenticate sources, validate measurements or establish scientific truth. The prior snapshot is caller-supplied and must be retained and governed by the surrounding application.
