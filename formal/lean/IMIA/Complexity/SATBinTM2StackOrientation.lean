import Mathlib
import IMIA.Complexity.SATBinTM2SplitStreamCorrespondence
import IMIA.Complexity.SATBinTM2CNFPayload

/-!
# W27.83 — Gate B3b.11: retained-stack orientation

Every scanner retention transition prepends the consumed bit to its target
stack. This module proves the exact fold law: after consuming a stream from
left to right, the physical stack is the reverse of that stream (relative to
its initial contents). Reversing the physical stack therefore recovers the
stream in scan order.

The result is a stack-update invariant, not yet a proof that a complete
FinTM2 run consumes precisely the canonical split streams. That execution
simulation remains a separate obligation.
-/

namespace IMIA.Complexity

/-- Model repeated TM2 push operations on a Boolean stack. -/
def satBinPushBits (initial bits : List Bool) : List Bool :=
  bits.foldl (fun stack bit => bit :: stack) initial

/-- Each consumed bit is pushed at the head, so the final stack is the
reverse of the consumed stream followed by its initial contents. -/
theorem satBinPushBits_eq_reverse_append (initial bits : List Bool) :
    satBinPushBits initial bits = bits.reverse ++ initial := by
  induction bits generalizing initial with
  | nil => simp [satBinPushBits]
  | cons bit rest ih =>
      simp [satBinPushBits, List.foldl_cons, ih, List.reverse_cons,
        List.append_assoc]

/-- Reversing a stack after left-to-right pushes recovers the consumed
stream, followed by the reversed initial stack. -/
theorem satBinPushBits_reverse (initial bits : List Bool) :
    (satBinPushBits initial bits).reverse =
      initial.reverse ++ bits := by
  rw [satBinPushBits_eq_reverse_append]
  simp [List.reverse_append, List.append_assoc]

/-- From an empty stack, the reverse of the physical retained stack is
exactly the stream in its original scan order. -/
theorem satBinPushBits_empty_reverse (bits : List Bool) :
    (satBinPushBits [] bits).reverse = bits := by
  simpa using satBinPushBits_reverse [] bits

/-- Clause-header retention and literal-record retention obey the same
orientation law independently; interleaving their pushes does not mix their
logical streams because each role has its own stack. -/
theorem satBin_split_stack_orientation
    (headers literals : List Bool) :
    (satBinPushBits [] headers).reverse = headers ∧
    (satBinPushBits [] literals).reverse = literals := by
  exact ⟨satBinPushBits_empty_reverse headers,
    satBinPushBits_empty_reverse literals⟩

/-- The concrete payload scanner's retention targets are distinct stack
roles, so the two orientation invariants refer to independent storage. -/
theorem satBin_payload_retention_stacks_distinct :
    SATBinStack.clauseData ≠ SATBinStack.literalData := by
  decide

end IMIA.Complexity
