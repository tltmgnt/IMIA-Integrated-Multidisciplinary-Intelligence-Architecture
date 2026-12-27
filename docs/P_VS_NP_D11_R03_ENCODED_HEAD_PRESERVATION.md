# D11-R03: encoded head-invariant preservation

## Result

The Lean module `SingleTapeEncodedHeadPreservation.lean` composes two
existing results:

1. `stepConfig_preserves_exactly_one_head`: a deterministic semantic
   single-tape transition preserves the unique global head marker.
2. `encodeTMConfig_preserves_exactly_one_head`: encoding a semantic
   configuration with one head yields exactly one active position/state
   wire.

The composition proves that encoding the semantic successor configuration
preserves the global exactly-one-head wire invariant.

## Scope

This closes the semantic-to-encoded invariant bridge. It does not prove
that a Boolean circuit layer computes the encoded successor, nor does it
instantiate the local transition table as a gate-level network. Those
remain separate machine-to-circuit obligations. No P-vs-NP conclusion is
claimed.

## Verification

Pending exact-head CI, pinned Lean formal check, and real Lean replay.
