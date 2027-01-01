import Mathlib

namespace IMIA.Research.NavierStokes.EQ01

/-- The multiplicity of coordinate j in an ordered tuple of m coordinate directions. -/
def coordinateMultiplicity {d m : ℕ} (i : Fin m → Fin d) (j : Fin d) : ℕ :=
  Fintype.card {k : Fin m // i k = j}

/-- Every ordered tuple has total coordinate multiplicity equal to its order.
The proof counts the same finite set by coordinate label and by tuple position.
This is combinatorial only; it does not assert mixed-partial symmetry. -/
theorem sum_coordinateMultiplicity_eq_order
    {d m : ℕ} (i : Fin m → Fin d) :
    (∑ j : Fin d, coordinateMultiplicity i j) = m := by
  classical
  calc
    (∑ j : Fin d, coordinateMultiplicity i j) =
        Fintype.card (Σ j : Fin d, {k : Fin m // i k = j}) := by
          simp [coordinateMultiplicity]
    _ = Fintype.card (Fin m) := Fintype.card_congr (Equiv.sigmaFiberEquiv i)
    _ = m := Fintype.card_fin m

/-- Every natural-valued multi-index of total order m is realized by an
ordered tuple of m coordinate directions.

This is the converse finite-combinatorial statement to the total-count
identity above. It does not identify tuples that differ by permutation,
and it makes no smoothness or mixed-partial claim. -/
theorem exists_tuple_with_coordinateMultiplicity
    {d m : ℕ} (α : Fin d → ℕ)
    (hα : (∑ j : Fin d, α j) = m) :
    ∃ i : Fin m → Fin d,
      ∀ j : Fin d, coordinateMultiplicity i j = α j := by
  classical
  let β := Σ j : Fin d, Fin (α j)
  have hcard : Fintype.card (Fin m) = Fintype.card β := by
    simp [β, hα]
  let e : Fin m ≃ β := Fintype.equivOfCardEq hcard
  let i : Fin m → Fin d := fun k => (e k).1
  refine ⟨i, ?_⟩
  intro j
  have hfiber : {k : Fin m // i k = j} ≃ Fin (α j) := by
    refine
      { toFun := fun k => Fin.cast (congrArg α k.property) (e k.1).2
        invFun := fun n => ⟨e.symm ⟨j, n⟩, by simp [i]⟩
        left_inv := ?_
        right_inv := ?_ }
    · intro k
      apply Subtype.ext
      apply e.injective
      apply Sigma.ext
      · change j = i k.1
        exact k.property.symm
      · apply Fin.ext
        simp [i, k.property]
    · intro n
      apply Fin.ext
      simp [i]
  simpa [coordinateMultiplicity] using Fintype.card_congr hfiber

end IMIA.Research.NavierStokes.EQ01
