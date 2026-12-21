import Mathlib

namespace IMIA

/-- A small starter theorem used to validate the pinned Lean/Mathlib toolchain. -/
theorem nat_add_zero (n : Nat) : n + 0 = n := by
  simp

/-- A second elementary identity, retained as a smoke-test theorem. -/
theorem nat_zero_add (n : Nat) : 0 + n = n := by
  simp

end IMIA
