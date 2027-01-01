import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.SATBinTM2Skeleton
import IMIA.Complexity.SATBinTM2Frame

/-!
# W27.76 — Gate B3b.7: concrete TM2 CNF header parser

The frame machine stores extracted instance bits by pushing each consumed bit,
so the resulting stack is in reverse input order. This machine first reverses
that stack into scratch, then consumes the unary variable-count and
clause-count headers. Their values are represented as unary Boolean stacks:
indexCounter stores the variable count and clauseCounter stores the clause
count. The remaining scratch suffix is the clause payload in original order.

This is a header submachine only. It does not yet parse clauses/literals,
validate assignment length, evaluate clauses, prove equivalence with
decodeSATBinCNFFields, or establish a uniform polynomial runtime.
-/

namespace IMIA.Complexity

/-- Finite control labels for orientation repair and two unary CNF headers. -/
inductive SATBinCNFHeaderLabel
  | reverseInstance
  | variableHeader
  | clauseHeader
  | headersComplete
  | rejected
  deriving DecidableEq, Fintype, Repr

/-- Reverse the frame machine's instance stack, then parse the two unary
headers. All data and counters remain on finite-alphabet stacks. -/
def satBinCNFHeaderTM2 : Turing.FinTM2 where
  K := SATBinStack
  k₀ := SATBinStack.input
  k₁ := SATBinStack.output
  Γ _ := Bool
  Λ := SATBinCNFHeaderLabel
  main := SATBinCNFHeaderLabel.reverseInstance
  σ := Option Bool
  initialState := none
  m
    | SATBinCNFHeaderLabel.reverseInstance =>
        Turing.TM2.Stmt.pop SATBinStack.instanceBits
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol.isSome)
            (Turing.TM2.Stmt.push SATBinStack.scratch
              (fun symbol => symbol.getD false)
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinCNFHeaderLabel.reverseInstance)))
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinCNFHeaderLabel.variableHeader)))
    | SATBinCNFHeaderLabel.variableHeader =>
        Turing.TM2.Stmt.pop SATBinStack.scratch
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol == some true)
            (Turing.TM2.Stmt.push SATBinStack.indexCounter
              (fun _ => true)
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinCNFHeaderLabel.variableHeader)))
            (Turing.TM2.Stmt.branch
              (fun symbol => symbol == some false)
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinCNFHeaderLabel.clauseHeader))
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinCNFHeaderLabel.rejected))))
    | SATBinCNFHeaderLabel.clauseHeader =>
        Turing.TM2.Stmt.pop SATBinStack.scratch
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol == some true)
            (Turing.TM2.Stmt.push SATBinStack.clauseCounter
              (fun _ => true)
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinCNFHeaderLabel.clauseHeader)))
            (Turing.TM2.Stmt.branch
              (fun symbol => symbol == some false)
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinCNFHeaderLabel.headersComplete))
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinCNFHeaderLabel.rejected))))
    | SATBinCNFHeaderLabel.headersComplete => Turing.TM2.Stmt.halt
    | SATBinCNFHeaderLabel.rejected => Turing.TM2.Stmt.halt

/-- The header parser has five finite control labels. -/
theorem satBinCNFHeaderTM2_label_count :
    Fintype.card SATBinCNFHeaderLabel = 5 := by
  decide

/-- Reversal consumes one instance bit and pushes it onto scratch. -/
theorem satBinCNFHeaderTM2_reverse_bit_step
    (bit : Bool) (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.instanceBits = bit :: rest) :
    Turing.TM2.stepAux
      (satBinCNFHeaderTM2.m SATBinCNFHeaderLabel.reverseInstance)
      none stackState =
      { l := some SATBinCNFHeaderLabel.reverseInstance
        var := some bit
        stk := Function.update
          (Function.update stackState SATBinStack.instanceBits rest)
          SATBinStack.scratch (bit :: stackState SATBinStack.scratch) } := by
  simp [satBinCNFHeaderTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- Exhausting the instance stack completes orientation repair and starts
parsing the variable-count header. -/
theorem satBinCNFHeaderTM2_reverse_complete_step
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.instanceBits = []) :
    Turing.TM2.stepAux
      (satBinCNFHeaderTM2.m SATBinCNFHeaderLabel.reverseInstance)
      none stackState =
      { l := some SATBinCNFHeaderLabel.variableHeader
        var := none
        stk := Function.update stackState SATBinStack.instanceBits [] } := by
  simp [satBinCNFHeaderTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- A true variable-header bit is consumed and counted on indexCounter. -/
theorem satBinCNFHeaderTM2_variable_true_step
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = true :: rest) :
    Turing.TM2.stepAux
      (satBinCNFHeaderTM2.m SATBinCNFHeaderLabel.variableHeader)
      none stackState =
      { l := some SATBinCNFHeaderLabel.variableHeader
        var := some true
        stk := Function.update
          (Function.update stackState SATBinStack.scratch rest)
          SATBinStack.indexCounter (true :: stackState SATBinStack.indexCounter) } := by
  simp [satBinCNFHeaderTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- The false variable-header delimiter starts the clause-count header. -/
theorem satBinCNFHeaderTM2_variable_delimiter_step
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = false :: rest) :
    Turing.TM2.stepAux
      (satBinCNFHeaderTM2.m SATBinCNFHeaderLabel.variableHeader)
      none stackState =
      { l := some SATBinCNFHeaderLabel.clauseHeader
        var := some false
        stk := Function.update stackState SATBinStack.scratch rest } := by
  simp [satBinCNFHeaderTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- EOF before the variable-header delimiter rejects. -/
theorem satBinCNFHeaderTM2_variable_eof_step
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = []) :
    Turing.TM2.stepAux
      (satBinCNFHeaderTM2.m SATBinCNFHeaderLabel.variableHeader)
      none stackState =
      { l := some SATBinCNFHeaderLabel.rejected
        var := none
        stk := Function.update stackState SATBinStack.scratch [] } := by
  simp [satBinCNFHeaderTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- A true clause-header bit is consumed and counted on clauseCounter. -/
theorem satBinCNFHeaderTM2_clause_true_step
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = true :: rest) :
    Turing.TM2.stepAux
      (satBinCNFHeaderTM2.m SATBinCNFHeaderLabel.clauseHeader)
      none stackState =
      { l := some SATBinCNFHeaderLabel.clauseHeader
        var := some true
        stk := Function.update
          (Function.update stackState SATBinStack.scratch rest)
          SATBinStack.clauseCounter (true :: stackState SATBinStack.clauseCounter) } := by
  simp [satBinCNFHeaderTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- The false clause-header delimiter completes both headers. -/
theorem satBinCNFHeaderTM2_clause_delimiter_step
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = false :: rest) :
    Turing.TM2.stepAux
      (satBinCNFHeaderTM2.m SATBinCNFHeaderLabel.clauseHeader)
      none stackState =
      { l := some SATBinCNFHeaderLabel.headersComplete
        var := some false
        stk := Function.update stackState SATBinStack.scratch rest } := by
  simp [satBinCNFHeaderTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- EOF before the clause-header delimiter rejects. -/
theorem satBinCNFHeaderTM2_clause_eof_step
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = []) :
    Turing.TM2.stepAux
      (satBinCNFHeaderTM2.m SATBinCNFHeaderLabel.clauseHeader)
      none stackState =
      { l := some SATBinCNFHeaderLabel.rejected
        var := none
        stk := Function.update stackState SATBinStack.scratch [] } := by
  simp [satBinCNFHeaderTM2, Turing.TM2.stepAux, hinput, Function.update]

end IMIA.Complexity
