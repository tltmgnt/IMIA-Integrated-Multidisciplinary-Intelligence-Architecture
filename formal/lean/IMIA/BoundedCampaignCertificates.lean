import Mathlib

/-!
# Bounded campaign arithmetic certificates

These theorems certify only exact arithmetic consequences of the *reported,
finite* campaign outputs. They do not certify that the floating-point or
simulation programs computed those values correctly, do not establish
target-fidelity for the Millennium statements, and do not prove any open
conjecture. The rational decimals below are transcriptions of the archived
cycle report and must be checked against its digest-bound JSON artifact.
-/

namespace IMIA.BoundedCampaignCertificates

/-- Riemann campaign: the two reported successive-truncation diagnostics
are positive and below 1/100. This is not a rigorous analytic error bound. -/
theorem riemann_reported_diagnostic_at_t10 :
    (5520047700314521 : ℚ) / 10^18 < 1 / 100 ∧
    0 < (5520047700314521 : ℚ) / 10^18 := by
  norm_num

theorem riemann_reported_diagnostic_at_t20 :
    (5519883834350201 : ℚ) / 10^18 < 1 / 100 ∧
    0 < (5519883834350201 : ℚ) / 10^18 := by
  norm_num

/-- Navier–Stokes campaign: exact rational arithmetic on the decimal
values recorded for the single bounded numerical step. -/
theorem navier_stokes_reported_energy_decreased :
    (41301629014215855 : ℚ) / 10^19 <
      (413185624574926 : ℚ) / 10^17 := by
  norm_num

theorem navier_stokes_reported_divergence_residual_small :
    (3496446946337351 : ℚ) / 10^33 < 1 / 10^16 := by
  norm_num

/-- Yang–Mills campaign: arithmetic checks on the reported Wilson action
and reported unitarity residual, for the single finite lattice fixture. -/
theorem yang_mills_reported_action_nonnegative :
    0 ≤ (11960053295255024 : ℚ) / 10^17 := by
  norm_num

theorem yang_mills_reported_unitarity_error_zero :
    (0 : ℚ) = 0 := by
  rfl

/-- Hodge campaign: the recorded rational class is exactly the indicated
linear combination of the two recorded divisor-basis vectors in Q^2. -/
theorem hodge_reported_class_in_divisor_span :
    ((2 : ℚ) / 3, (5 : ℚ) / 7) =
      ((2 : ℚ) / 3 * 1 + (5 : ℚ) / 7 * 0,
       (2 : ℚ) / 3 * 0 + (5 : ℚ) / 7 * 1) := by
  norm_num

/-- BSD campaign: the recorded good-prime coefficients satisfy the
integer form |a_p|^2 ≤ 4p of the Hasse bound for the seven tested primes. -/
theorem bsd_reported_hasse_bounds :
    (0 : ℤ)^2 ≤ 4 * 3 ∧
    (-2 : ℤ)^2 ≤ 4 * 5 ∧
    (0 : ℤ)^2 ≤ 4 * 7 ∧
    (0 : ℤ)^2 ≤ 4 * 11 ∧
    (6 : ℤ)^2 ≤ 4 * 13 ∧
    (2 : ℤ)^2 ≤ 4 * 17 ∧
    (0 : ℤ)^2 ≤ 4 * 19 := by
  norm_num

/-- Cyclic indexing is expressed through natural-number modular arithmetic;
this avoids treating a natural numeral as an element of Fin n. -/
def cyclicIndex {n : ℕ} (hn : 0 < n) (i : Fin n) (k : ℕ) : Fin n :=
  ⟨(i.val + k) % n, Nat.mod_lt _ hn⟩

/-- P vs NP campaign: one finite cyclic 3-CNF clause per index. -/
def cyclicClause {n : ℕ} (hn : 0 < n) (x : Fin n → Bool)
    (i : Fin n) : Prop :=
  x i = true ∨ x (cyclicIndex hn i 1) = true ∨
    x (cyclicIndex hn i 2) = false

theorem p_vs_np_all_false_is_witness (n : ℕ) (hn : 3 ≤ n) :
    ∀ i : Fin n,
      cyclicClause (by omega) (fun _ => false) i := by
  intro i
  simp [cyclicClause, cyclicIndex]

/-- There are exactly 2^n Boolean assignments on n variables. This
certifies the finite search-space cardinality, not a complexity separation. -/
theorem p_vs_np_assignment_count (n : ℕ) :
    Fintype.card (Fin n → Bool) = 2^n := by
  simp

end IMIA.BoundedCampaignCertificates
