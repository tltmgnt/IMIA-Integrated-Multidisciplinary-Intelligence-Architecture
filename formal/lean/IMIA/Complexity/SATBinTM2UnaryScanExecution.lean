import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.FinTM2Execution
import IMIA.Complexity.SATBinTM2UnaryScan

/-!
# W27.73 — Gate B3b.5: lift unary scanner transitions to bundled execution

The unary scanner's earlier transition lemmas described TM2.stepAux directly.
This module states the same three cases through the bundled FinTM2 execution
interface used by the repository's finite-machine execution helpers.

These are exact one-advance results. They do not yet establish an n-step
invariant, full pair-frame parsing, suffix preservation beyond the immediate
transition, or a polynomial-time bound.
-/

namespace IMIA.Complexity

/-- A leading true symbol advances the bundled machine to the scan label,
consuming the input head and pushing one true bit to the frame counter. -/
theorem satBinUnaryScan_true_advance (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = true :: rest) :
    finTM2Advance satBinUnaryScan
      ({ l := some SATBinUnaryScanLabel.scan
         var := none
         stk := stackState } : satBinUnaryScan.Cfg) =
      { l := some SATBinUnaryScanLabel.scan
        var := some true
        stk := Function.update
          (Function.update stackState SATBinStack.input rest)
          SATBinStack.frameCounter (true :: stackState SATBinStack.frameCounter) } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinUnaryScan, Turing.TM2.stepAux, hinput, Function.update] <;> rfl

/-- A false symbol advances the bundled machine to its delimiter-complete
label, consuming the delimiter without changing the frame counter. -/
theorem satBinUnaryScan_false_advance (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = false :: rest) :
    finTM2Advance satBinUnaryScan
      ({ l := some SATBinUnaryScanLabel.scan
         var := none
         stk := stackState } : satBinUnaryScan.Cfg) =
      { l := some SATBinUnaryScanLabel.delimiter
        var := some false
        stk := Function.update stackState SATBinStack.input rest } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinUnaryScan, Turing.TM2.stepAux, hinput, Function.update] <;> rfl

/-- Empty input advances to the distinct reject label rather than the
delimiter-complete label. -/
theorem satBinUnaryScan_eof_advance
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = []) :
    finTM2Advance satBinUnaryScan
      ({ l := some SATBinUnaryScanLabel.scan
         var := none
         stk := stackState } : satBinUnaryScan.Cfg) =
      { l := some SATBinUnaryScanLabel.rejected
        var := none
        stk := Function.update stackState SATBinStack.input [] } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinUnaryScan, Turing.TM2.stepAux, hinput, Function.update] <;> rfl

/-- A true-prefix transition is independent of the TM2 auxiliary register.
This generalization is required for iterating the scanner: after the first
pop, the register contains the previously consumed symbol rather than none. -/
theorem satBinUnaryScan_true_advance_of_variable
    (currentVar : Option Bool) (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = true :: rest) :
    finTM2Advance satBinUnaryScan
      ({ l := some SATBinUnaryScanLabel.scan
         var := currentVar
         stk := stackState } : satBinUnaryScan.Cfg) =
      { l := some SATBinUnaryScanLabel.scan
        var := some true
        stk := Function.update
          (Function.update stackState SATBinStack.input rest)
          SATBinStack.frameCounter (true :: stackState SATBinStack.frameCounter) } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinUnaryScan, Turing.TM2.stepAux, hinput, Function.update] <;> rfl

end IMIA.Complexity
