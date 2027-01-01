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
  let e : (Σ j : Fin d, {k : Fin m // i k = j}) ≃ Fin m where
    toFun := fun (p : Σ j : Fin d, {k : Fin m // i k = j}) => p.2.val
    invFun := fun (k : Fin m) =>
      (⟨i k, ⟨k, rfl⟩⟩ : Σ j : Fin d, {k : Fin m // i k = j})
    left_inv := by
      rintro ⟨j, ⟨k, hk⟩⟩
      subst j
      rfl
    right_inv := by
      intro k
      rfl
  calc
    (∑ j : Fin d, coordinateMultiplicity i j) =
        Fintype.card (Σ j : Fin d, {k : Fin m // i k = j}) := by
          simp [coordinateMultiplicity]
    _ = Fintype.card (Fin m) := Fintype.card_congr e
    _ = m := Fintype.card_fin m

end IMIA.Research.NavierStokes.EQ01
