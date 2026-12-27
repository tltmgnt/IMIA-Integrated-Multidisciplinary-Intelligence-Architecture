import IMIA.Complexity.ManyOneReduction
import IMIA.Complexity.PolynomialBounds

/-!
# P versus NP — D5 formal assurance boundary

This module reuses proved abstract closure results. It does not formalize
Turing-machine encodings, Cook-Levin, the concrete 3SAT language, or a
machine-to-circuit simulation. In particular, it is not a P-versus-NP proof.
-/

namespace IMIA.Complexity

/-- D4-A1: composition of two monotone polynomially bounded cost functions
preserves the abstract PolyTime property. This is a cost-function theorem;
it does not establish that a proposed SAT solver exists or is correct. -/
theorem pvnp_A1_two_stage_runtime_composition
    (t u : ℕ → ℕ)
    (ht : PolyTime t) (hu : PolyTime u) :
    PolyTime (fun n => u (t n)) :=
  PolyTime.comp ht hu

/-- Abstract NP-complete anchor: in a supplied ComplexityModel, a language
declared NP-complete belongs to P exactly when P and NP agree extensionally
over every language in that model.

The concrete 3SAT instantiation still requires a faithful binary encoding,
a concrete complexity model, and an independently established
NP-completeness theorem. -/
theorem pvnp_abstract_np_complete_anchor
    {α : Type}
    (M : ComplexityModel α)
    (sat : Language α)
    (hSAT : NPComplete M sat) :
    M.InP sat ↔ (∀ A : Language α, M.InP A ↔ M.InNP A) :=
  complete_in_p_iff_p_eq_np M hSAT

end IMIA.Complexity
