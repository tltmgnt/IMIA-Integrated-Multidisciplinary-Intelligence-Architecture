import Mathlib

/-!
# W27.46: Polynomial-time many-one reduction laws

This file formalizes the algebraic laws and the NP-completeness consequence
through an explicit complexity-model interface.

The interface deliberately separates the abstract closure laws used here
from a concrete Turing-machine cost model, binary encodings, and a formal
Cook--Levin theorem. No claim is made that those concrete ingredients are
implemented by this file.
-/

namespace IMIA.Complexity

universe u

/-- A decision language over a fixed input type. -/
abbrev Language (α : Type u) := α → Prop

/-- A polynomial-time many-one reduction, relative to an explicitly supplied
    predicate for polynomial-time maps. -/
def PolytimeManyOneReduces
    {α : Type u}
    (IsPolytime : (α → α) → Prop)
    (A B : Language α) : Prop :=
  ∃ f : α → α, IsPolytime f ∧ ∀ x, A x ↔ B (f x)

/-- The minimal laws expected of a polynomial-time map predicate. -/
structure ReductionLaws (α : Type u) where
  IsPolytime : (α → α) → Prop
  identity_polytime : IsPolytime id
  composition_polytime :
    ∀ {f g : α → α}, IsPolytime f → IsPolytime g →
      IsPolytime (g ∘ f)

/-- Every language reduces to itself by the identity map. -/
theorem reduces_refl
    {α : Type u} (M : ReductionLaws α) (A : Language α) :
    PolytimeManyOneReduces M.IsPolytime A A := by
  exact ⟨id, M.identity_polytime, fun _ => Iff.rfl⟩

/-- Polynomial-time many-one reductions compose. The proof uses the
    explicit closure-under-composition law in ReductionLaws. -/
theorem reduces_trans
    {α : Type u} (M : ReductionLaws α)
    {A B C : Language α}
    (hAB : PolytimeManyOneReduces M.IsPolytime A B)
    (hBC : PolytimeManyOneReduces M.IsPolytime B C) :
    PolytimeManyOneReduces M.IsPolytime A C := by
  obtain ⟨f, hf, hAB_correct⟩ := hAB
  obtain ⟨g, hg, hBC_correct⟩ := hBC
  refine ⟨g ∘ f, M.composition_polytime hf hg, ?_⟩
  intro x
  exact (hAB_correct x).trans (hBC_correct (f x))

/-- An abstract complexity-class model. p_preimage states the standard
    closure property that a polynomial-time target decider composed with a
    polynomial-time many-one reduction gives a polynomial-time source decider.
    It is an explicit interface obligation, not an unproved claim about a
    particular machine encoding. -/
structure ComplexityModel (α : Type u) extends ReductionLaws α where
  InP : Language α → Prop
  InNP : Language α → Prop
  p_subset_np : ∀ {A : Language α}, InP A → InNP A
  p_preimage :
    ∀ {A B : Language α},
      PolytimeManyOneReduces IsPolytime A B → InP B → InP A

/-- NP-completeness is defined using the model's NP class and its
    polynomial-time many-one reductions. -/
def NPComplete
    {α : Type u} (M : ComplexityModel α) (B : Language α) : Prop :=
  M.InNP B ∧
    ∀ A : Language α, M.InNP A →
      PolytimeManyOneReduces M.IsPolytime A B

/-- If an NP-complete language is in P, then every language in NP is in P. -/
theorem np_subset_p_of_complete_in_p
    {α : Type u} (M : ComplexityModel α)
    {B : Language α}
    (hcomplete : NPComplete M B) (hB : M.InP B) :
    ∀ A : Language α, M.InNP A → M.InP A := by
  intro A hA
  exact M.p_preimage (hcomplete.2 A hA) hB

/-- If any NP-complete language is in P, then P and NP agree extensionally
    on every language in the model. -/
theorem p_iff_np_of_complete_in_p
    {α : Type u} (M : ComplexityModel α)
    {B : Language α}
    (hcomplete : NPComplete M B) (hB : M.InP B) :
    ∀ A : Language α, M.InP A ↔ M.InNP A := by
  intro A
  constructor
  · exact M.p_subset_np
  · exact np_subset_p_of_complete_in_p M hcomplete hB A

/-- Conversely, if P and NP agree extensionally, every NP-complete language
    belongs to P (because it belongs to NP by definition). -/
theorem complete_in_p_of_p_iff_np
    {α : Type u} (M : ComplexityModel α)
    {B : Language α}
    (hcomplete : NPComplete M B)
    (hclasses : ∀ A : Language α, M.InP A ↔ M.InNP A) :
    M.InP B :=
  (hclasses B).2 hcomplete.1

/-- For an NP-complete language B, membership in P is equivalent to
    extensional equality of P and NP in the supplied model. -/
theorem complete_in_p_iff_p_eq_np
    {α : Type u} (M : ComplexityModel α)
    {B : Language α}
    (hcomplete : NPComplete M B) :
    M.InP B ↔ (∀ A : Language α, M.InP A ↔ M.InNP A) := by
  constructor
  · exact p_iff_np_of_complete_in_p M hcomplete
  · exact complete_in_p_of_p_iff_np M hcomplete

/-- Conditional SAT corollary: instantiate sat with a concrete SAT
    language and supply its NP-completeness proof in the same model.
    This theorem does not itself construct SAT's encoding or prove
    Cook--Levin. -/
theorem sat_in_p_iff_p_eq_np
    {α : Type u} (M : ComplexityModel α)
    (sat : Language α)
    (hSAT : NPComplete M sat) :
    M.InP sat ↔ (∀ A : Language α, M.InP A ↔ M.InNP A) :=
  complete_in_p_iff_p_eq_np M hSAT

end IMIA.Complexity
