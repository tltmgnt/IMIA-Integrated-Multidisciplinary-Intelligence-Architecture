import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.FinTM2Execution
import IMIA.Complexity.SATBinTM2Frame

/-!
# W27.75 — Gate B3b.7: bundled execution semantics for SAT_bin framing

These theorems lift the frame machine's primitive transition equations through
the repository's FinTM2 execution interface. This makes the exact machine
steps composable with finTM2RunN and the existing execution/complexity layer.

This module proves only local execution semantics. It does not yet prove a
whole-input parser refinement, total halting, CNF evaluation, or a polynomial
runtime bound.
-/

namespace IMIA.Complexity

/-- A leading true prefix bit advances the bundled frame machine, consumes
that input bit, and records one unary counter bit. -/
theorem satBinFrameTM2_prefix_true_advance
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = true :: rest) :
    finTM2Advance satBinFrameTM2
      ({ l := some SATBinFrameLabel.prefix
         var := none
         stk := stackState } : satBinFrameTM2.Cfg) =
      { l := some SATBinFrameLabel.prefix
        var := some true
        stk := Function.update
          (Function.update stackState SATBinStack.input rest)
          SATBinStack.frameCounter (true :: stackState SATBinStack.frameCounter) } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinFrameTM2, Turing.TM2.stepAux, hinput, Function.update] <;> rfl

/-- The false delimiter advances to payload mode and is not copied to the
instance payload. -/
theorem satBinFrameTM2_delimiter_advance
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = false :: rest) :
    finTM2Advance satBinFrameTM2
      ({ l := some SATBinFrameLabel.prefix
         var := none
         stk := stackState } : satBinFrameTM2.Cfg) =
      { l := some SATBinFrameLabel.payload
        var := some false
        stk := Function.update stackState SATBinStack.input rest } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinFrameTM2, Turing.TM2.stepAux, hinput, Function.update] <;> rfl

/-- If the prefix ends before its delimiter, the bundled machine advances
to the explicit rejecting label. -/
theorem satBinFrameTM2_prefix_eof_advance
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = []) :
    finTM2Advance satBinFrameTM2
      ({ l := some SATBinFrameLabel.prefix
         var := none
         stk := stackState } : satBinFrameTM2.Cfg) =
      { l := some SATBinFrameLabel.rejected
        var := none
        stk := Function.update stackState SATBinStack.input [] } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinFrameTM2, Turing.TM2.stepAux, hinput, Function.update] <;> rfl

/-- With a positive frame counter, one payload bit is consumed and pushed
onto the instance stack. The input suffix and counter suffix are preserved. -/
theorem satBinFrameTM2_payload_bit_advance
    (bit : Bool) (counterRest inputRest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hcounter : stackState SATBinStack.frameCounter = true :: counterRest)
    (hinput : stackState SATBinStack.input = bit :: inputRest) :
    finTM2Advance satBinFrameTM2
      ({ l := some SATBinFrameLabel.payload
         var := none
         stk := stackState } : satBinFrameTM2.Cfg) =
      { l := some SATBinFrameLabel.payload
        var := some bit
        stk := Function.update
          (Function.update
            (Function.update stackState SATBinStack.frameCounter counterRest)
            SATBinStack.input inputRest)
          SATBinStack.instanceBits (bit :: stackState SATBinStack.instanceBits) } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinFrameTM2, Turing.TM2.stepAux, hcounter, hinput,
    Function.update] <;> rfl

/-- A positive frame counter with exhausted input advances to rejection. -/
theorem satBinFrameTM2_payload_eof_advance
    (counterRest : List Bool) (stackState : SATBinStack → List Bool)
    (hcounter : stackState SATBinStack.frameCounter = true :: counterRest)
    (hinput : stackState SATBinStack.input = []) :
    finTM2Advance satBinFrameTM2
      ({ l := some SATBinFrameLabel.payload
         var := none
         stk := stackState } : satBinFrameTM2.Cfg) =
      { l := some SATBinFrameLabel.rejected
        var := none
        stk := Function.update
          (Function.update stackState SATBinStack.frameCounter counterRest)
          SATBinStack.input [] } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinFrameTM2, Turing.TM2.stepAux, hcounter, hinput,
    Function.update] <;> rfl

end IMIA.Complexity
