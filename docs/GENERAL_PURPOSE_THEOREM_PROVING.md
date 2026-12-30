# IMIA General-Purpose Theorem Proving

## GTP-01 — Universal theorem representation

GTP-01 introduces a versioned, domain-extensible theorem specification and an
adapter into the existing ProofRegistry. It is the common input contract for
later formalization, proof search, counterexample search, and verification
engines. It does not implement an AI proof searcher or claim general-purpose
theorem-proving capability by itself.

## Contract

The imia.general-theorem.v1 contract records stable theorem identity, title,
mathematical domain, exact submitted statement, statement language and
formalization-review state, explicit scope, quantified variables, definitions,
assumptions, conclusion, external theorem/lemma dependencies, and proof
obligations with status and evidence references.

The JSON Schema is schemas/general_theorem.schema.json. The Python reference
implementation is src/imia/theorem_contract.py.

## API

```python
from imia.proof_registry import ProofRegistry
from imia.theorem_contract import create_theorem_spec, register_theorem_spec

spec = create_theorem_spec(
    theorem_id="thm-nat-add-zero",
    title="Natural-number right identity",
    domain="number_theory",
    statement_text="For every natural number n, n + 0 = n.",
    variables=[{
        "id": "var-n", "symbol": "n", "type": "Nat", "quantifier": "FORALL"
    }],
    assumptions=[{"id": "A-natural", "statement": "n is a natural number."}],
    proof_obligations=[{
        "id": "O-main", "statement": "Show n + 0 = n.", "status": "OPEN"
    }],
)
registry = register_theorem_spec(ProofRegistry(), spec)
```

Registration creates a PROPOSED claim in the existing proof registry and
records the canonical theorem-spec digest in provenance. Declared assumptions
become registry assumptions and dependency edges. External dependencies must
already exist in the registry. Registration is copy-on-write and never promotes
a claim. Existing ProofRegistry, CampaignEvidenceRegistry, and TECT-X remain
the authorities for claim/evidence governance.

## Integrity and validation

validate_theorem_spec checks required fields, identifier uniqueness,
quantifier/status enums, local dependency references, cycle freedom, and
evidence references for obligations marked DISCHARGED. canonical_theorem_json
and theorem_digest provide deterministic serialization and a SHA-256
integrity identifier.

The digest does not authenticate the author, prove the statement, establish
semantic equivalence, or validate source quality. JSON Schema and Python
validation are complementary; callers should run both at boundaries.

## Explicit limits

- No natural-language theorem parser is included.
- No Lean code is generated or executed.
- No proof search, tactic synthesis, symbolic solver, or counterexample engine
  is included in GTP-01.
- FORMALIZED is caller-declared metadata, not a compiler result.
- DISCHARGED records evidence references, not proof acceptance.
- Bounded/finite/conditional scope is retained explicitly and cannot silently
  be described as unrestricted.
- The contract does not determine whether assumptions are mathematically
  necessary or sufficient.

## Verification

```bash
python -m pytest -q tests/test_theorem_contract.py
python -m json.tool schemas/general_theorem.schema.json
```

Exact-head CI and independent review are required before acceptance. No
theorem-proving capability beyond representation and registration is claimed.


## GTP-02 — Human-reviewed theorem-to-Lean binding

GTP-02 adds `imia.gtp_lean_binding`, an adapter from the GTP-01 theorem
contract to the existing guarded `imia.lean_sublemma_runner`. It binds the
canonical theorem-contract digest, exact proposition text, assumption IDs and
text, external dependencies, Lean source SHA-256, and exact import list. A
human reviewer must mark the theorem statement REVIEWED or FORMALIZED and
supply review metadata before a binding is accepted.

See [GTP-02 reviewed Lean binding](GTP_02_REVIEWED_LEAN_BINDING.md). A Lean
compile result validates only the encoded declaration; the binding records
statement fidelity as human-attested, not machine-proved. No claim is promoted
and the ProofRegistry is not mutated by this adapter.
