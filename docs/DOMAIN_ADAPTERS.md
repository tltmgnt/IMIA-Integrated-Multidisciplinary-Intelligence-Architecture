# Initial Scientific Domain Adapters

## Purpose

IMIA's shared `ScientificSystem` contract represents entities, relations,
constraints, observations, assumptions, and metadata. Domain adapters add
lightweight checks for discipline-specific metadata without forcing all
disciplines into one ontology.

The first adapter set covers mathematics, physics, chemistry, biology, and
engineering. Adapters return an `AdapterResult` containing errors, warnings,
and the checks performed.

## Current checks

| Adapter | Illustrative metadata checks |
|---|---|
| Mathematics | Statements for theorem/conjecture/proof/definition nodes; proof-system label for proof nodes |
| Physics | Units for quantities/observables/parameters; regime for model nodes |
| Chemistry | Curated chemical identifier for species/compounds/elements; reaction-balance record |
| Biology | Taxon or experimental context for organism/tissue/cell/sample; stable identifier for genes/proteins/metabolites |
| Engineering | Specification for components/subsystems/interfaces; verification method for components/subsystems |

Missing domain metadata currently produces warnings, not scientific rejection. Shared-contract violations and adapter/domain mismatches are errors.

## Example

```python
from imia.adapters import validate_domain
from imia.contracts import Node, ScientificSystem

system = ScientificSystem(
    system_id="physics-example",
    title="Oscillator model",
    domain="physics",
    nodes=[
        Node(
            id="frequency",
            label="Natural frequency",
            kind="quantity",
            attributes={"unit": "Hz"},
        )
    ],
)
result = validate_domain(system)
print(result.to_dict())
```

## Important limits

These are initial metadata adapters, not full discipline-specific reasoning
engines. They do not prove theorems, derive physical laws, balance reactions,
identify organisms, establish causal mechanisms, certify designs, or validate
experimental results. A warning-free result means only that the implemented
metadata checks passed.

Domain-specific semantics must remain explicit. Units and dimensions must be
checked with the unit subsystem; identifiers should resolve against trusted,
versioned registries; mathematical proofs require proof-assistant or other
independent checking; chemical validity requires chemistry-aware tooling;
biological claims require context and reproducible evidence; engineering
verification must be tied to requirements, test methods, and acceptance
criteria.

Cross-domain mappings are hypotheses until their semantic and empirical
validity is independently established.
