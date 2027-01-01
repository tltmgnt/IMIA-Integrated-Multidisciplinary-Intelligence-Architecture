import Mathlib
import IMIA.Research.NavierStokes.EQ01.Combinatorics

/-!
# Navier–Stokes EQ-01: one direction of derivative-norm comparison

This module proves only the elementary implication from the operator norm of
an iterated Frechet derivative to its value on a tuple of unit directions.
It does not prove the converse finite-dimensional estimate, identify all
ordered coordinate tuples with Clay multi-index derivatives, or resolve
within-domain derivatives at the time boundary.
-/

namespace IMIA.Research.NavierStokes.EQ01

/-- The coordinatewise absolute-value sum on a finite-dimensional real
Euclidean space is bounded by the square root of the dimension times the
Euclidean norm. This is the Cauchy--Schwarz factor needed in EQ01-L2. -/
theorem euclideanSpace_sum_abs_le_sqrt_card_mul_norm
    {ι : Type*} [Fintype ι]
    (x : EuclideanSpace ℝ ι) :
    (∑ i, |x i|) ≤ Real.sqrt (Fintype.card ι : ℝ) * ‖x‖ := by
  have hcs :
      (∑ i, |x i|) ^ 2 ≤
        (Fintype.card ι : ℝ) * ∑ i, |x i| ^ 2 := by
    simpa using
      (sq_sum_le_card_mul_sum_sq (s := Finset.univ)
        (f := fun i : ι => |x i|))
  have hnorm :
      ‖x‖ ^ 2 = ∑ i, |x i| ^ 2 := by
    rw [EuclideanSpace.norm_eq]
    rw [Real.sq_sqrt]
    · simp
    · exact Finset.sum_nonneg fun i hi => sq_nonneg ‖x i‖
  have hsum : 0 ≤ ∑ i, |x i| :=
    Finset.sum_nonneg fun i hi => abs_nonneg (x i)
  have hcard : 0 ≤ (Fintype.card ι : ℝ) := Nat.cast_nonneg _
  have hsqrt : 0 ≤ Real.sqrt (Fintype.card ι : ℝ) :=
    Real.sqrt_nonneg _
  have hnorm_nonneg : 0 ≤ ‖x‖ := norm_nonneg _
  apply (sq_le_sq₀ hsum (mul_nonneg hsqrt hnorm_nonneg)).mp
  calc
    (∑ i, |x i|) ^ 2 ≤
        (Fintype.card ι : ℝ) * ∑ i, |x i| ^ 2 := hcs
    _ = (Real.sqrt (Fintype.card ι : ℝ) * ‖x‖) ^ 2 := by
      rw [mul_pow, Real.sq_sqrt hcard, hnorm]

/-- A continuous multilinear map evaluated on unit vectors is bounded by
its operator norm. This is the operator-to-coordinate direction needed by
EQ-01; the proof is the standard multilinear operator-norm inequality. -/
theorem continuousMultilinearMap_apply_norm_le_of_unit
    {E F : Type*}
    [NormedAddCommGroup E] [NormedSpace ℝ E]
    [NormedAddCommGroup F] [NormedSpace ℝ F]
    (m : ℕ)
    (T : ContinuousMultilinearMap ℝ (fun _ : Fin m => E) F)
    (v : Fin m → E)
    (hv : ∀ i, ‖v i‖ = 1) :
    ‖T v‖ ≤ ‖T‖ := by
  calc
    ‖T v‖ ≤ ‖T‖ * ∏ i, ‖v i‖ :=
      ContinuousMultilinearMap.le_opNorm T v
    _ = ‖T‖ := by simp [hv]

/-- The operator-to-unit-direction estimate for iterated Frechet derivatives.
The statement is uniform in the point and the function because it is a
pointwise consequence of the operator norm definition. -/
theorem iteratedFDeriv_apply_norm_le_of_unit
    {E F : Type*}
    [NormedAddCommGroup E] [NormedSpace ℝ E]
    [NormedAddCommGroup F] [NormedSpace ℝ F]
    (f : E → F) (x : E) (m : ℕ)
    (v : Fin m → E)
    (hv : ∀ i, ‖v i‖ = 1) :
    ‖iteratedFDeriv ℝ m f x v‖ ≤ ‖iteratedFDeriv ℝ m f x‖ := by
  exact continuousMultilinearMap_apply_norm_le_of_unit
    m (iteratedFDeriv ℝ m f x) v hv

/-- The corresponding pointwise estimate for iterated derivatives within
an arbitrary set. This preserves the within-derivative rather than
silently replacing it with an unrestricted derivative at boundary points. -/
theorem iteratedFDerivWithin_apply_norm_le_of_unit
    {E F : Type*}
    [NormedAddCommGroup E] [NormedSpace ℝ E]
    [NormedAddCommGroup F] [NormedSpace ℝ F]
    (f : E → F) (s : Set E) (x : E) (m : ℕ)
    (v : Fin m → E)
    (hv : ∀ i, ‖v i‖ = 1) :
    ‖iteratedFDerivWithin ℝ m f s x v‖ ≤
      ‖iteratedFDerivWithin ℝ m f s x‖ := by
  exact continuousMultilinearMap_apply_norm_le_of_unit
    m (iteratedFDerivWithin ℝ m f s x) v hv

/-- Multiplying an established nonnegative decay bound by a fixed
nonnegative dimension/order constant preserves the bound after absorbing
that constant into the multiplicative decay coefficient. This is only the
scalar absorption step; it does not establish the derivative norm comparison
or any uniformity in derivative order. -/
theorem absorb_nonnegative_constant_into_decay_bound
    {A C W D : ℝ}
    (h_bound : A ≤ C * W)
    (h_constant : 0 ≤ D) :
    D * A ≤ (D * C) * W := by
  calc
    D * A ≤ D * (C * W) :=
      mul_le_mul_of_nonneg_left h_bound h_constant
    _ = (D * C) * W := by ring

end IMIA.Research.NavierStokes.EQ01
