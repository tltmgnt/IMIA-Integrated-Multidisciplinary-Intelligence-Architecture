import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.SATBinTM2Skeleton

/-!
# W27.72 — Gate B3b.4: distinguish unary delimiter from unexpected EOF

The scan consumes each leading true bit and copies it to the frame counter.
A false symbol is consumed and enters the delimiter-complete label. An empty
input stack enters a distinct reject label. This separates a valid delimiter
from a truncated unary prefix at the machine-control level.

This is still only a scanner primitive: payload-length validation, suffix
preservation, end-to-end framing correctness, and a polynomial-time witness
remain separate obligations.
-/

namespace IMIA.Complexity

/-- The finite control labels distinguish scanning, valid delimiter, and EOF rejection. -/
inductive SATBinUnaryScanLabel
  | scan
  | delimiter
  | rejected
  deriving DecidableEq, Fintype, Repr

/-- Scan unary true bits, then branch separately on false delimiter versus EOF. -/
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
              (Turing.TM2.Stmt.goto (fun _ => SATBinUnaryScanLabel.scan)))
            (Turing.TM2.Stmt.branch
              (fun symbol => symbol == some false)
              (Turing.TM2.Stmt.goto (fun _ => SATBinUnaryScanLabel.delimiter))
              (Turing.TM2.Stmt.goto (fun _ => SATBinUnaryScanLabel.rejected))))
    | SATBinUnaryScanLabel.delimiter => Turing.TM2.Stmt.halt
    | SATBinUnaryScanLabel.rejected => Turing.TM2.Stmt.halt

/-- The scanner has three finite control labels. -/
theorem satBinUnaryScan_label_count :
    Fintype.card SATBinUnaryScanLabel = 3 := by
  decide

/-- A leading true bit is consumed, copied to the frame counter, and loops. -/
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

/-- A false delimiter is consumed and enters the delimiter-complete label. -/
theorem satBinUnaryScan_false_step (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = false :: rest) :
    Turing.TM2.stepAux (satBinUnaryScan.m SATBinUnaryScanLabel.scan)
      none stackState =
      { l := some SATBinUnaryScanLabel.delimiter
        var := some false
        stk := Function.update stackState SATBinStack.input rest } := by
  simp [satBinUnaryScan, Turing.TM2.stepAux, hinput, Function.update]

/-- Empty input is not accepted as a delimiter: it enters the reject label. -/
theorem satBinUnaryScan_eof_step (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = []) :
    Turing.TM2.stepAux (satBinUnaryScan.m SATBinUnaryScanLabel.scan)
      none stackState =
      { l := some SATBinUnaryScanLabel.rejected
        var := none
        stk := Function.update stackState SATBinStack.input [] } := by
  simp [satBinUnaryScan, Turing.TM2.stepAux, hinput, Function.update]


/-- One successful scan iteration removes exactly one input bit. -/
theorem satBinUnaryScan_true_step_input_length (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = true :: rest) :
    ((Turing.TM2.stepAux (satBinUnaryScan.m SATBinUnaryScanLabel.scan)
      none stackState).stk SATBinStack.input).length = rest.length := by
  rw [satBinUnaryScan_true_step rest stackState hinput]
  simp only [Function.update_self,
    Function.update_of_ne (by decide : SATBinStack.input ≠ SATBinStack.frameCounter)]

/-- One successful scan iteration adds exactly one bit to the frame counter. -/
theorem satBinUnaryScan_true_step_counter_length (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = true :: rest) :
    ((Turing.TM2.stepAux (satBinUnaryScan.m SATBinUnaryScanLabel.scan)
      none stackState).stk SATBinStack.frameCounter).length =
        (stackState SATBinStack.frameCounter).length + 1 := by
  rw [satBinUnaryScan_true_step rest stackState hinput]
  simp only [Function.update_self,
    Function.update_of_ne (by decide : SATBinStack.frameCounter ≠ SATBinStack.input),
    List.length_cons]

end IMIA.Complexity
