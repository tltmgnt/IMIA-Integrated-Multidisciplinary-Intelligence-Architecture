import Mathlib

namespace IMIA.PvsNP

/-- If the time horizon dominates the input length, the unrolling rectangle
    has quadratic area in the time horizon. -/
theorem single_tape_unrolling_rectangle_bound
    (n T : ℕ) (hn : n ≤ T) :
    (T + 1) * (n + 2 * T + 1) ≤ 3 * (T + 1) ^ 2 := by
  have hwidth : n + 2 * T + 1 ≤ 3 * (T + 1) := by omega
  calc
    (T + 1) * (n + 2 * T + 1)
        ≤ (T + 1) * (3 * (T + 1)) :=
          Nat.mul_le_mul_left (T + 1) hwidth
    _ = 3 * (T + 1) ^ 2 := by ring

/-- A polynomial time bound yields a polynomial unrolling-area bound. -/
theorem single_tape_polynomial_area_bound
    (n T c d : ℕ)
    (hn : n ≤ T)
    (hT : T ≤ c * (n + 1) ^ d) :
    (T + 1) * (n + 2 * T + 1)
      ≤ 3 * (c + 1) ^ 2 * (n + 1) ^ (2 * d) := by
  have harea := single_tape_unrolling_rectangle_bound n T hn
  have hTplus : T + 1 ≤ (c + 1) * (n + 1) ^ d := by
    calc
      T + 1 ≤ c * (n + 1) ^ d + 1 := Nat.add_le_add_right hT 1
      _ ≤ c * (n + 1) ^ d + (n + 1) ^ d := by
        have hone : 1 ≤ (n + 1) ^ d := Nat.one_le_pow d (n + 1) (by omega)
        omega
      _ = (c + 1) * (n + 1) ^ d := by ring
  calc
    (T + 1) * (n + 2 * T + 1) ≤ 3 * (T + 1) ^ 2 := harea
    _ ≤ 3 * ((c + 1) * (n + 1) ^ d) ^ 2 := by
      gcongr
    _ = 3 * (c + 1) ^ 2 * (n + 1) ^ (d * 2) := by
      rw [mul_pow, ← pow_mul]
      ring
    _ = 3 * (c + 1) ^ 2 * (n + 1) ^ (2 * d) := by
      rw [Nat.mul_comm d 2]

end IMIA.PvsNP
