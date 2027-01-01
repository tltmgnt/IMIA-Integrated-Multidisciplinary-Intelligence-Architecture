import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.SATBinTM2Skeleton

/-!
# W27.74 — Gate B3b.6: concrete unary-frame and payload extraction machine

This machine advances beyond the halt-only skeleton and standalone unary
scanner. It consumes the unary word-length prefix, rejects a missing delimiter,
then consumes exactly that many payload bits into the instance stack. The
remaining input stack is the certificate suffix; the extracted instance is
stored in reverse push order (the stack head is the last consumed bit).

This is a framing submachine only. It does not yet parse CNF fields, compare
the certificate length with the variable count, evaluate clauses, or establish
a polynomial-time witness for the complete SAT verifier.
-/

namespace IMIA.Complexity

/-- Finite labels for unary framing and exact-length payload extraction. -/
inductive SATBinFrameLabel
  | prefix
  | payload
  | complete
  | rejected
  deriving DecidableEq, Fintype, Repr

/-- The frame machine uses finite Boolean stack alphabets and finite control.
The unary prefix is represented physically on frameCounter; no natural
number or unbounded cursor occurs in the machine state. -/
def satBinFrameTM2 : Turing.FinTM2 where
  K := SATBinStack
  k₀ := SATBinStack.input
  k₁ := SATBinStack.output
  Γ _ := Bool
  Λ := SATBinFrameLabel
  main := SATBinFrameLabel.prefix
  σ := Option Bool
  initialState := none
  m
    | SATBinFrameLabel.prefix =>
        Turing.TM2.Stmt.pop SATBinStack.input
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol == some true)
            (Turing.TM2.Stmt.push SATBinStack.frameCounter
              (fun _ => true)
              (Turing.TM2.Stmt.goto (fun _ => SATBinFrameLabel.prefix)))
            (Turing.TM2.Stmt.branch
              (fun symbol => symbol == some false)
              (Turing.TM2.Stmt.goto (fun _ => SATBinFrameLabel.payload))
              (Turing.TM2.Stmt.goto (fun _ => SATBinFrameLabel.rejected))))
    | SATBinFrameLabel.payload =>
        Turing.TM2.Stmt.pop SATBinStack.frameCounter
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol == none)
            (Turing.TM2.Stmt.goto (fun _ => SATBinFrameLabel.complete))
            (Turing.TM2.Stmt.branch
              (fun symbol => symbol == some true)
              (Turing.TM2.Stmt.pop SATBinStack.input
                (fun _ symbol => symbol)
                (Turing.TM2.Stmt.branch
                  (fun symbol => symbol.isSome)
                  (Turing.TM2.Stmt.push SATBinStack.instanceBits
                    (fun symbol => symbol.getD false)
                    (Turing.TM2.Stmt.goto (fun _ => SATBinFrameLabel.payload)))
                  (Turing.TM2.Stmt.goto (fun _ => SATBinFrameLabel.rejected))))
              (Turing.TM2.Stmt.goto (fun _ => SATBinFrameLabel.rejected))))
    | SATBinFrameLabel.complete => Turing.TM2.Stmt.halt
    | SATBinFrameLabel.rejected => Turing.TM2.Stmt.halt

/-- The frame machine has four finite control labels. -/
theorem satBinFrameTM2_label_count :
    Fintype.card SATBinFrameLabel = 4 := by
  decide

/-- A true prefix symbol is consumed and represented by one unary counter bit. -/
theorem satBinFrameTM2_prefix_true_step
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = true :: rest) :
    Turing.TM2.stepAux (satBinFrameTM2.m SATBinFrameLabel.prefix)
      none stackState =
      { l := some SATBinFrameLabel.prefix
        var := some true
        stk := Function.update
          (Function.update stackState SATBinStack.input rest)
          SATBinStack.frameCounter (true :: stackState SATBinStack.frameCounter) } := by
  simp [satBinFrameTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- The false delimiter is consumed and starts payload extraction. -/
theorem satBinFrameTM2_delimiter_step
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = false :: rest) :
    Turing.TM2.stepAux (satBinFrameTM2.m SATBinFrameLabel.prefix)
      none stackState =
      { l := some SATBinFrameLabel.payload
        var := some false
        stk := Function.update stackState SATBinStack.input rest } := by
  simp [satBinFrameTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- EOF before the delimiter is a rejecting transition, not a valid empty prefix. -/
theorem satBinFrameTM2_prefix_eof_step
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.input = []) :
    Turing.TM2.stepAux (satBinFrameTM2.m SATBinFrameLabel.prefix)
      none stackState =
      { l := some SATBinFrameLabel.rejected
        var := none
        stk := Function.update stackState SATBinStack.input [] } := by
  simp [satBinFrameTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- An exhausted frame counter terminates extraction and leaves the certificate
suffix untouched on the input stack. -/
theorem satBinFrameTM2_payload_complete_step
    (stackState : SATBinStack → List Bool)
    (hcounter : stackState SATBinStack.frameCounter = []) :
    Turing.TM2.stepAux (satBinFrameTM2.m SATBinFrameLabel.payload)
      none stackState =
      { l := some SATBinFrameLabel.complete
        var := none
        stk := Function.update stackState SATBinStack.frameCounter [] } := by
  simp [satBinFrameTM2, Turing.TM2.stepAux, hcounter, Function.update]

/-- One payload bit is consumed and pushed onto the instance stack. -/
theorem satBinFrameTM2_payload_bit_step
    (bit : Bool) (counterRest inputRest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hcounter : stackState SATBinStack.frameCounter = true :: counterRest)
    (hinput : stackState SATBinStack.input = bit :: inputRest) :
    Turing.TM2.stepAux (satBinFrameTM2.m SATBinFrameLabel.payload)
      none stackState =
      { l := some SATBinFrameLabel.payload
        var := some bit
        stk := Function.update
          (Function.update
            (Function.update stackState SATBinStack.frameCounter counterRest)
            SATBinStack.input inputRest)
          SATBinStack.instanceBits (bit :: stackState SATBinStack.instanceBits) } := by
  simp [satBinFrameTM2, Turing.TM2.stepAux, hcounter, hinput,
    Function.update, bit]

/-- A short payload rejects while a positive frame counter remains. -/
theorem satBinFrameTM2_payload_eof_step
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hcounter : stackState SATBinStack.frameCounter = true :: rest)
    (hinput : stackState SATBinStack.input = []) :
    Turing.TM2.stepAux (satBinFrameTM2.m SATBinFrameLabel.payload)
      none stackState =
      { l := some SATBinFrameLabel.rejected
        var := none
        stk := Function.update
          (Function.update stackState SATBinStack.frameCounter rest)
          SATBinStack.input [] } := by
  simp [satBinFrameTM2, Turing.TM2.stepAux, hcounter, hinput,
    Function.update]

end IMIA.Complexity
