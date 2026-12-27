import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.SATBinTM2Skeleton

/-!
# W27.71 — Gate B3b.3: executable TM2 unary-prefix scan primitive

Unlike the finite-structure scaffold, this module defines a nontrivial TM2
program. Each true input symbol is popped, copied to the frame-counter stack,
and control returns to the scan label. A false symbol is consumed as the
delimiter and halts. Empty input also halts; distinguishing malformed EOF
from a delimiter and validating the payload are later obligations.

The theorems below establish exact one-transition semantics, not a complete
framing simulation or a polynomial-time verifier.
-/

namespace IMIA.Complexity

/-- The two finite control labels for the unary-prefix scan. -/
inductive SATBinUnaryScanLabel
  | scan
  | halted
  deriving DecidableEq, Fintype, Repr

/-- TM2 program: transfer each leading true bit from input to frameCounter.
A false head is consumed as the delimiter; EOF halts as an incomplete frame. -/
def satBinUnaryScan : Turing.FinTM2 where
  K := SATBinStack
  k₀ := SATBinStack.input
  k₁ := SATBinStack.output
  Γ _ := Bool
  Λ := SATBinUnaryScanLabel
  main := SATBinUnaryScanLabel.scan
  σ := Option Bool
  initialState := none
  m
    | SATBinUnaryScanLabel.scan =>
        Turing.TM2.Stmt.pop SATBinStack.input
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol == some true)
            (Turing.TM2.Stmt.push SATBinStack.frameCounter
              (fun _ => true)
              (Turing.TM2.Stmt.goto (fun _ => SATBinUnaryScanLabel.scan))
            )
            Turing.TM2.Stmt.halt)
    | SATBinUnaryScanLabel.halted => Turing.TM2.Stmt.halt

/-- The scan machine has two finite labels. -/
theorem satBinUnaryScan_label_count :
    Fintype.card SATBinUnaryScanLabel = 2 := by
  decide

/-- Exact one-step behavior on a leading true: the input head is removed,
one true bit is pushed onto the counter stack, and control loops to scan. -/
theorem satBinUnaryScan_true_step (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = true :: rest) :
    Turing.TM2.stepAux (satBinUnaryScan.m SATBinUnaryScanLabel.scan)
      none stackState =
      { l := some SATBinUnaryScanLabel.scan
        var := some true
        stk := Function.update
          (Function.update stackState SATBinStack.input rest)
          SATBinStack.frameCounter (true :: stackState SATBinStack.frameCounter) } := by
  simp [satBinUnaryScan, Turing.TM2.stepAux, hinput, Function.update]

/-- Exact one-step behavior on the false delimiter: it is consumed and
the machine halts without changing the counter stack. -/
theorem satBinUnaryScan_false_step (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = false :: rest) :
    Turing.TM2.stepAux (satBinUnaryScan.m SATBinUnaryScanLabel.scan)
      none stackState =
      { l := none
        var := some false
        stk := Function.update stackState SATBinStack.input rest } := by
  simp [satBinUnaryScan, Turing.TM2.stepAux, hinput, Function.update]

end IMIA.Complexity
