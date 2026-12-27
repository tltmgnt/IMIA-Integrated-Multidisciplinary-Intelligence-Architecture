# P versus NP — D5 Formal Assurance Record

**Artifact:** `IMIA-PVNP-D5-001`  
**Status:** Partial formalization submitted for CI verification  
**Claim state:** `PROPOSED`  
**Solution claim:** None

## 1. Existing Lean environment

The repository already has a pinned Lean 4 / Mathlib project under `formal/lean` (Lean `leanprover/lean4:v4.37.1`, Mathlib `v4.37.1`). Existing complexity modules include:

- `IMIA.Complexity.PolynomialBounds`: `IsPolyBounded`, closure under addition, multiplication, and composition, and the `PolyTime` structure.
- `IMIA.Complexity.ManyOneReduction`: abstract polynomial-time reductions, an explicit `ComplexityModel` interface, and the conditional NP-complete-language-in-P iff P=NP theorem.

D5 reuses these established formal results rather than creating duplicate definitions or silently strengthening their scope.

## 2. New Lean declarations

New module: `formal/lean/IMIA/PvsNPAssurance.lean`.

1. `pvnp_A1_two_stage_runtime_composition` applies `PolyTime.comp` to two monotone polynomially bounded cost functions. This verifies a two-stage cost-composition lemma only. It does not provide a SAT solver, establish correctness, or prove a machine implementation's cost model.
2. `pvnp_abstract_np_complete_anchor` exposes the abstract NP-complete anchor from `ManyOneReduction`. It is conditional on a supplied `ComplexityModel` and `NPComplete` witness. It does not itself encode 3SAT, prove Cook–Levin, or establish that a concrete implementation satisfies the abstract interface.

The module is added to the aggregate `IMIA.lean` import target. CI must build both `IMIA.PvsNPAssurance` directly and the aggregate `IMIA` target; building only `IMIA.Basic` does not compile this module. The D5 axiom inventory is emitted by `IMIA/PvsNPAxiomAudit.lean` and retained as a commit-specific CI artifact.

## 3. Explicitly not formalized

- **D4-B1:** a concrete deterministic Turing-machine-to-Boolean-circuit simulation with an explicit encoding and size bound. The inspected modules do not provide this theorem; it remains a separate formalization task.
- **D4-A2/A3:** no all-input structural parameter bound, fallback algorithm, or candidate solver correctness/termination theorem exists.
- **D4-B2/B3:** no unrestricted 3SAT circuit lower bound or restricted-to-unrestricted transfer theorem exists.

These open obligations are not represented by axioms, placeholders, `sorry`, or `admit`.

## 4. Required verification record

The exact-head CI must compile `IMIA.PvsNPAssurance` and the aggregate `IMIA` target with the pinned Lean toolchain, and retain the declaration-level axiom inventory. The CI build is evidence for the actual imported declarations, not just the separate `IMIA.Basic` smoke test. Before a theorem is treated as verified, record:
- exact repository commit and Lean toolchain;
- resolved Mathlib dependency revision from the CI log (the current project does not commit a Lake lock manifest);
- declaration and import inventory;
- the retained `#print axioms` artifact for each target declaration;
- successful kernel build output;
- independent statement-fidelity review.

A successful build verifies only the encoded declarations relative to their imports and axioms. It does not establish that an abstract model is the intended Turing-machine model or that an abstract language is concrete 3SAT.

## 5. Acceptance

D5 adds a small, scoped formal assurance layer. It establishes no new P-versus-NP result and does not advance any open D1/D4 obligation to `SUPPORTED` or `VALIDATED`. The positive and negative resolution branches remain open.
