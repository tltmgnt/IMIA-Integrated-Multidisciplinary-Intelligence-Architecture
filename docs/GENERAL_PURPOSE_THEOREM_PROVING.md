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

## GTP-03 — Bounded proof-search orchestration

imia.gtp_proof_search.bounded_proof_search coordinates a caller-supplied
candidate stream and verifier under a hard candidate-count budget. Candidate
theorem digests must match the pinned theorem digest. A candidate is accepted
only when the verifier reports LEAN_ACCEPTED and the candidate contains a
non-empty proof artifact. Backend exceptions and malformed results are
recorded as rejected attempts; candidate-stream exceptions return ERROR.
EXHAUSTED means the stream ended at or before the budget; LIMIT_REACHED means
a further candidate existed after the budget. The one-item look-ahead used to
distinguish exact exhaustion is consumed. EXHAUSTED and LIMIT_REACHED are not
proof success. This is orchestration, not an autonomous tactic generator or a
complete search strategy; the backend and verifier are supplied by callers.

## GTP-04 — Finite counterexample adapter

imia.gtp_counterexample.search_counterexample wraps the existing finite
lemma checker and binds its result to a theorem digest. It preserves the exact
finite-domain scope, checked/applicable counts, counterexample, and explicit
universal_proof=false / claim_promoted=false fields. A finite
counterexample can falsify a universally quantified claim only when the
caller-supplied predicates faithfully encode that claim and the witness is in
scope. A finite pass establishes no unrestricted theorem.

## GTP-05 — Reusable lemma catalogue

imia.gtp_lemma_library provides immutable, digest-addressed lemma records
and deterministic lexical retrieval by domain and query terms. Duplicate IDs
with changed content are rejected. Retrieval is discovery assistance only:
records are digest-checked on registration and retrieval; duplicate IDs and
tampered records are rejected. Records are not automatically imported into a
theorem dependency graph, trusted, or accepted as proof premises. Source and
assumptions remain explicit record fields and require independent review.

## GTP-06 — Proof-artifact audit

imia.gtp_independent_verifier.audit_proof_artifact performs a read-only
second-pass consistency audit over a pinned theorem digest, proof-artifact
bytes, a verifier record, and an explicit axiom allow-list. It checks artifact
digest equality, LEAN_ACCEPTED, theorem binding, and explicit axiom
inventory. Missing axiom inventory fails closed. This is not a second Lean
kernel, does not replay Lean, and does not independently establish proof
soundness; true independent verification remains pending.

## GTP-07 — Evaluation interface

imia.gtp_benchmark.evaluate_search_cases aggregates explicitly labelled
search outcomes and domain-stratified counts while keeping EXHAUSTED,
LIMIT_REACHED, ERROR, and NOT_RUN distinct. It is a descriptive metric
layer, not a benchmark corpus or empirical performance claim. Representative,
blinded, independently curated multi-domain benchmark datasets remain
required.

### Parallel slice assurance boundary

These modules are independent primitives coordinated around the GTP-01 theorem
digest and GTP-02 reviewed Lean binding. They do not generate Lean tactics,
prove semantic fidelity, execute untrusted code safely, authenticate lemma
sources, independently replay proof artifacts, or promote ProofRegistry claims.
All acceptance and governance transitions remain outside these modules.


## Component eventuality inventory

The scoped event inventory, JSON Schema, test mapping, and explicit unimplemented
lifecycle boundaries are recorded in
[GTP parallel engine eventuality matrix](GTP_PARALLEL_ENGINE_EVENTUALITY_MATRIX.md)
and [machine-readable catalog](GTP_PARALLEL_ENGINE_EVENTUALITY_CATALOG.json).
The catalog is not the canonical repository-wide event taxonomy and does not
replace ResearchEventStore, CampaignEvidenceRegistry, or TECT-X.
