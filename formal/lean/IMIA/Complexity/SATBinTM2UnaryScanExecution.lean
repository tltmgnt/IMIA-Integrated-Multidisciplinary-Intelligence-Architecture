import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.FinTM2Execution
import IMIA.Complexity.SATBinTM2UnaryScan

/-!
# W27.73 — Gate B3b.5: lift unary scanner transitions to bundled execution

The unary scanner's earlier transition lemmas described TM2.stepAux directly.
This module states the same three cases through the bundled FinTM2 execution
interface used by the repository's finite-machine execution helpers.

These include exact one-advance results and an n-step invariant for an
all-true unary prefix. They do not establish full pair-frame parsing,
delimiter/payload refinement, or a polynomial-time bound.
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

/-- Scanning a unary prefix of exactly n true symbols preserves the
remaining input suffix and prepends exactly n true symbols to the frame
counter. The auxiliary register may contain any value initially; after a
nonempty prefix it records the last consumed true symbol.

This is an n-step scanner invariant, not a complete framed-input parser or
a polynomial-time verifier theorem. -/
theorem satBinUnaryScan_true_prefix_run
    (n : ℕ) (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (currentVar : Option Bool)
    (hinput : stackState SATBinStack.input = List.replicate n true ++ rest) :
    let result := finTM2RunN satBinUnaryScan n
      ({ l := some SATBinUnaryScanLabel.scan
         var := currentVar
         stk := stackState } : satBinUnaryScan.Cfg)
    result.l = some SATBinUnaryScanLabel.scan ∧
      result.var = (if n = 0 then currentVar else some true) ∧
      result.stk SATBinStack.input = rest ∧
      result.stk SATBinStack.frameCounter =
        List.replicate n true ++ stackState SATBinStack.frameCounter := by
  induction n generalizing currentVar stackState with
  | zero =>
      have hinput0 : stackState SATBinStack.input = rest := by
        simpa using hinput
      dsimp [finTM2RunN]
      exact ⟨rfl, rfl, hinput0, rfl⟩
  | succ n ih =>
      have hhead : stackState SATBinStack.input =
          true :: (List.replicate n true ++ rest) := by
        simpa [List.replicate_succ] using hinput
      have hstep := satBinUnaryScan_true_advance_of_variable
        currentVar (List.replicate n true ++ rest) stackState hhead
      let nextStackState :=
        (Function.update
          (Function.update stackState SATBinStack.input
            (List.replicate n true ++ rest))
          SATBinStack.frameCounter
          (true :: stackState SATBinStack.frameCounter))
      have htail :
          nextStackState SATBinStack.input = List.replicate n true ++ rest := by
        simp [nextStackState, Function.update]
      have hrec := ih nextStackState (some true) htail
      have hreplicate : ∀ k : ℕ,
          List.replicate k true ++ [true] = true :: List.replicate k true := by
        intro k
        induction k with
        | zero => rfl
        | succ k ih =>
            change true :: (List.replicate k true ++ [true]) =
              true :: (true :: List.replicate k true)
            exact congrArg (List.cons true) ih
      have hcounter :
          List.replicate n true ++
              (true :: stackState SATBinStack.frameCounter) =
            List.replicate (n + 1) true ++
              stackState SATBinStack.frameCounter := by
        calc
          List.replicate n true ++
              (true :: stackState SATBinStack.frameCounter) =
            (List.replicate n true ++ [true]) ++
              stackState SATBinStack.frameCounter := by
                change List.replicate n true ++
                  ([true] ++ stackState SATBinStack.frameCounter) = _
                rw [← List.append_assoc]
          _ = (true :: List.replicate n true) ++
              stackState SATBinStack.frameCounter := by
                rw [hreplicate n]
          _ = List.replicate (n + 1) true ++
              stackState SATBinStack.frameCounter := by
                simp [List.replicate_succ]
      dsimp [finTM2RunN]
      rw [hstep]
      rcases hrec with ⟨hl, hv, hi, hf⟩
      have hframe :
          (finTM2RunN satBinUnaryScan n
            ({ l := some SATBinUnaryScanLabel.scan
               var := some true
               stk := nextStackState } : satBinUnaryScan.Cfg)).stk
              SATBinStack.frameCounter =
            List.replicate (n + 1) true ++
              stackState SATBinStack.frameCounter := by
        calc
          _ = List.replicate n true ++
              nextStackState SATBinStack.frameCounter := hf
          _ = List.replicate (n + 1) true ++
              stackState SATBinStack.frameCounter := by
                simpa [nextStackState, Function.update] using hcounter
      exact ⟨hl, by
        simp only [Nat.succ_ne_zero]
        change (finTM2RunN satBinUnaryScan n
          ({ l := some SATBinUnaryScanLabel.scan
             var := some true
             stk := nextStackState } : satBinUnaryScan.Cfg)).var = some true
        exact hv, hi, hframe⟩

end IMIA.Complexity
