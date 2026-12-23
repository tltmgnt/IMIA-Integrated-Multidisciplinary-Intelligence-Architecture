# Architecture

```text
Domain JSON / Adapter
        ↓
ScientificSystem Contract → Validation + Content Fingerprint
        ↓
Typed Graph Representation
        ↓
Existing Observed-versus-Target Gap Analysis
        ↓
TIC: Stable Gap Records + GSI + Evidence/Uncertainty Coverage
        ↓
TIC: Non-executing Gap-resolution Plan
        ↓
Bounded Hypothesis Templates
        ↓
Evidence-linked Human/Domain Review
        ↓
Machine-readable JSON Report + Reproducible Artifacts
```

TIC is an additive coordination and prioritization layer. It reuses the
existing ScientificSystem contract and topology comparator. Its finite
simplicial homology helper computes Betti numbers over GF(2); it is not a
persistent-homology implementation. Evidence and uncertainty are only as
reliable as the supplied registered records. Cross-domain mappings require
domain-specific semantics and validation.

Structural analogy alone does not establish a shared mechanism or causal
relationship. A missing target relation is not evidence that the relation
exists in nature. TIC never promotes claims or executes physical experiments.
See [TOPOLOGICAL_INTELLIGENCE_CORE.md](TOPOLOGICAL_INTELLIGENCE_CORE.md) and
[TIC_BENCHMARKS.md](TIC_BENCHMARKS.md).
