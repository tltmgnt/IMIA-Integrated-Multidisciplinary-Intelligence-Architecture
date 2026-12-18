# Scientific State Model

Represent a modeled system as `S=(V,E,X,C,O,A,M)`: entities, relations, attributes, constraints, observations, assumptions, and metadata.

A target state is explicitly supplied by the researcher or domain adapter; IMIA does not infer the scientifically correct target automatically.

## Gap metric v1

`G = 0.4N + 0.4E + 0.2C`

- `N`: fraction of target nodes missing from the observed graph.
- `E`: fraction of target edges missing.
- `C`: fraction of target constraints missing or in a different state.

Weights are provisional. Components may be correlated. The scalar is not calibrated across disciplines; inspect the underlying mismatches.

## Future contract requirements

Typed quantities and units; dimensional analysis; evidence records with locators and provenance; uncertainty distributions; temporal and causal relations distinct from ordinary edges; schema migration; domain-specific validation suites.
