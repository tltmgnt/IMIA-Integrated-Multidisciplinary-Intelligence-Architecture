# IMIA Milestone 217 — Cross-Disciplinary Discovery & Connection Engine

## Objective

Identify candidate relationships between research gaps in different scientific domains. This milestone extends the Milestone 215 portfolio and Milestone 216 gap-intake records with a human-curated descriptor model for comparing structures, mechanisms, methods, and variables.

The output is a **candidate connection for review**, not a scientific discovery or a claim that a method transfers successfully.

## Connection workflow

1. Select two registered gap records from different domains.
2. Attach normalized, explicit descriptors to each gap:
   - shared system structures;
   - candidate mechanisms;
   - research methods;
   - measured or modeled variables.
3. Compute transparent set-overlap values by descriptor dimension.
4. Record a transfer question and a falsifiable prediction.
5. Record assumptions, evidence references, unresolved risks, and required independent reviews.
6. Rank candidates for review.
7. Only a separately governed review may change a candidate to SUPPORTED_FOR_TESTING; unresolved risks continue to block experiment-design eligibility.

## Scoring model

Version: `explicit_descriptor_overlap_v1`

For each descriptor dimension, overlap is Jaccard similarity:

`J(A,B) = |A ∩ B| / |A ∪ B|`

| Descriptor | Weight |
|---|---:|
| Shared structures | 35% |
| Candidate mechanisms | 30% |
| Methods | 20% |
| Variables | 15% |

The weighted score is 0–100. It measures descriptor overlap only. It does not measure causal equivalence, novelty, feasibility, or transfer validity. Descriptor labels must be normalized and curated; keyword coincidence is not enough.

## Hypothesis quality

Every candidate must state:
- a question about whether a structure or method can transfer across the two domains;
- a falsifiable prediction with observable variables and a possible disconfirming outcome;
- explicit mapping assumptions;
- evidence references and unresolved risks;
- independent domain-expert and methods review requirements.

Example hypothesis shape:

> If a proposed control-theoretic representation captures the relevant biological feedback mechanism, then a preregistered perturbation should produce a predicted response pattern; failure to observe that pattern under validated measurement conditions would count against the transfer hypothesis.

This is an illustrative template, not an empirical result.

## Governance and hard boundaries

- Only distinct domain IDs qualify as cross-disciplinary.
- A gap cannot be connected to itself.
- Candidate links require evidence references, assumptions, unresolved risks, and review requirements.
- Candidate state is not experiment authorization.
- Experiment-design eligibility requires state SUPPORTED_FOR_TESTING and an empty unresolved-risk list.
- No external literature retrieval, simulation, experiment, or scientific validation is performed by this module.
- Similarity scores cannot mutate source gap records or proof/scientific acceptance states.

## Acceptance criteria

1. Validate descriptors against registered gap records and distinct domains.
2. Compute deterministic overlap scores from the documented formula.
3. Require falsifiable predictions, assumptions, evidence references, risks, and reviews.
4. Detect duplicate IDs and content tampering.
5. Preserve candidates and unresolved risks in ranked reports.
6. Never claim transferability or discovery from descriptor overlap.
7. Keep experiment eligibility false until review state and blocker conditions are satisfied.

## Files

- `src/imia/cross_disciplinary_discovery_217.py`
- `tests/test_cross_disciplinary_discovery_217.py`

## Next work

Add validated literature/evidence connectors, semantic-but-auditable ontology mapping, cross-domain expert attestations, preregistered transfer experiments, and reproduction receipts. Any semantic model should produce traceable candidate mappings with counterexamples and human adjudication rather than silently treating embeddings or language similarity as scientific equivalence.
