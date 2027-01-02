import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.SATBinTM2Skeleton
import IMIA.Complexity.SATBinTM2CNFHeader

/-!
# W27.77 — Gate B3b.8: concrete TM2 clause/literal payload scanner

Starting with the suffix left by the CNF-header parser, scan exactly the
declared number of clauses. Each clause begins with a unary literal count;
each literal consists of a unary variable-index field followed by one polarity
bit. The clause and literal counters are stored on Boolean stacks.

This scanner preserves each clause's unary literal-count header on
clauseData and each literal's unary index and polarity on literalData, both
in reverse stream order. This retains clause boundaries for a later record
reconstruction pass. It does not enforce variable-index bounds, compare
assignment length, evaluate clauses, or prove semantic equivalence with the
canonical decoder.
-/

namespace IMIA.Complexity

/-- Finite control labels for clause counts and literal records. -/
inductive SATBinCNFPayloadLabel
  | beginClause
  | clauseHeader
  | beginLiteral
  | literalIndex
  | literalPolarity
  | finishLiteral
  | finishClause
  | checkTrailing
  | complete
  | rejected
  deriving DecidableEq, Fintype, Repr

/-- Scan the declared clause/literal structure. Counters are represented
physically on clauseCounter and literalCounter; no unbounded natural number
is stored in finite control. -/
def satBinCNFPayloadTM2 : Turing.FinTM2 where
  K := SATBinStack
  k₀ := SATBinStack.input
  k₁ := SATBinStack.output
  Γ _ := Bool
  Λ := SATBinCNFPayloadLabel
  main := SATBinCNFPayloadLabel.beginClause
  σ := Option Bool
  initialState := none
  m
    | SATBinCNFPayloadLabel.beginClause =>
        Turing.TM2.Stmt.pop SATBinStack.clauseCounter
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol.isSome)
            (Turing.TM2.Stmt.push SATBinStack.clauseCounter
              (fun symbol => symbol.getD false)
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinCNFPayloadLabel.clauseHeader)))
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinCNFPayloadLabel.checkTrailing)))
    | SATBinCNFPayloadLabel.clauseHeader =>
        Turing.TM2.Stmt.pop SATBinStack.scratch
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol == some true)
            (Turing.TM2.Stmt.push SATBinStack.literalCounter
              (fun _ => true)
              (Turing.TM2.Stmt.push SATBinStack.clauseData
                (fun _ => true)
                (Turing.TM2.Stmt.goto
                  (fun _ => SATBinCNFPayloadLabel.clauseHeader))))
            (Turing.TM2.Stmt.branch
              (fun symbol => symbol == some false)
              (Turing.TM2.Stmt.push SATBinStack.clauseData
                (fun _ => false)
                (Turing.TM2.Stmt.goto
                  (fun _ => SATBinCNFPayloadLabel.beginLiteral)))
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinCNFPayloadLabel.rejected))))
    | SATBinCNFPayloadLabel.beginLiteral =>
        Turing.TM2.Stmt.pop SATBinStack.literalCounter
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol.isSome)
            (Turing.TM2.Stmt.push SATBinStack.literalCounter
              (fun symbol => symbol.getD false)
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinCNFPayloadLabel.literalIndex)))
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinCNFPayloadLabel.finishClause)))
    | SATBinCNFPayloadLabel.literalIndex =>
        Turing.TM2.Stmt.pop SATBinStack.scratch
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol == some true)
            (Turing.TM2.Stmt.push SATBinStack.literalData
              (fun symbol => symbol.getD false)
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinCNFPayloadLabel.literalIndex)))
            (Turing.TM2.Stmt.branch
              (fun symbol => symbol == some false)
              (Turing.TM2.Stmt.push SATBinStack.literalData
                (fun symbol => symbol.getD false)
                (Turing.TM2.Stmt.goto
                  (fun _ => SATBinCNFPayloadLabel.literalPolarity)))
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinCNFPayloadLabel.rejected))))
    | SATBinCNFPayloadLabel.literalPolarity =>
        Turing.TM2.Stmt.pop SATBinStack.scratch
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol.isSome)
            (Turing.TM2.Stmt.push SATBinStack.literalData
              (fun symbol => symbol.getD false)
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinCNFPayloadLabel.finishLiteral)))
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinCNFPayloadLabel.rejected)))
    | SATBinCNFPayloadLabel.finishLiteral =>
        Turing.TM2.Stmt.pop SATBinStack.literalCounter
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol.isSome)
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinCNFPayloadLabel.beginLiteral))
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinCNFPayloadLabel.finishClause)))
    | SATBinCNFPayloadLabel.finishClause =>
        Turing.TM2.Stmt.pop SATBinStack.clauseCounter
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol.isSome)
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinCNFPayloadLabel.beginClause))
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinCNFPayloadLabel.checkTrailing)))
    | SATBinCNFPayloadLabel.checkTrailing =>
        Turing.TM2.Stmt.pop SATBinStack.scratch
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol.isSome)
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinCNFPayloadLabel.rejected))
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinCNFPayloadLabel.complete)))
    | SATBinCNFPayloadLabel.complete => Turing.TM2.Stmt.halt
    | SATBinCNFPayloadLabel.rejected => Turing.TM2.Stmt.halt

/-- The payload scanner uses nine finite control labels. -/
theorem satBinCNFPayloadTM2_label_count :
    Fintype.card SATBinCNFPayloadLabel = 10 := by
  decide

/-- A true bit in a clause's unary literal-count header is consumed and
represented on literalCounter. -/
theorem satBinCNFPayloadTM2_clause_count_true_step
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = true :: rest) :
    Turing.TM2.stepAux
      (satBinCNFPayloadTM2.m SATBinCNFPayloadLabel.clauseHeader)
      none stackState =
      { l := some SATBinCNFPayloadLabel.clauseHeader
        var := some true
        stk := Function.update
          (Function.update
            (Function.update stackState SATBinStack.scratch rest)
            SATBinStack.literalCounter
            (true :: stackState SATBinStack.literalCounter))
          SATBinStack.clauseData (true :: stackState SATBinStack.clauseData) } := by
  simp [satBinCNFPayloadTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- The false delimiter after a clause count begins literal scanning. -/
theorem satBinCNFPayloadTM2_clause_delimiter_step
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = false :: rest) :
    Turing.TM2.stepAux
      (satBinCNFPayloadTM2.m SATBinCNFPayloadLabel.clauseHeader)
      none stackState =
      { l := some SATBinCNFPayloadLabel.beginLiteral
        var := some false
        stk := Function.update
          (Function.update stackState SATBinStack.scratch rest)
          SATBinStack.clauseData (false :: stackState SATBinStack.clauseData) } := by
  simp [satBinCNFPayloadTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- EOF within a clause-count header rejects. -/
theorem satBinCNFPayloadTM2_clause_header_eof_step
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = []) :
    Turing.TM2.stepAux
      (satBinCNFPayloadTM2.m SATBinCNFPayloadLabel.clauseHeader)
      none stackState =
      { l := some SATBinCNFPayloadLabel.rejected
        var := none
        stk := Function.update stackState SATBinStack.scratch [] } := by
  simp [satBinCNFPayloadTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- A true bit in a literal's unary index field is consumed. -/
theorem satBinCNFPayloadTM2_literal_index_true_step
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = true :: rest) :
    Turing.TM2.stepAux
      (satBinCNFPayloadTM2.m SATBinCNFPayloadLabel.literalIndex)
      none stackState =
      { l := some SATBinCNFPayloadLabel.literalIndex
        var := some true
        stk := Function.update
          (Function.update stackState SATBinStack.scratch rest)
          SATBinStack.literalData
          (true :: stackState SATBinStack.literalData) } := by
  simp [satBinCNFPayloadTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- The false delimiter after a literal index requires a polarity bit. -/
theorem satBinCNFPayloadTM2_literal_index_delimiter_step
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = false :: rest) :
    Turing.TM2.stepAux
      (satBinCNFPayloadTM2.m SATBinCNFPayloadLabel.literalIndex)
      none stackState =
      { l := some SATBinCNFPayloadLabel.literalPolarity
        var := some false
        stk := Function.update
          (Function.update stackState SATBinStack.scratch rest)
          SATBinStack.literalData
          (false :: stackState SATBinStack.literalData) } := by
  simp [satBinCNFPayloadTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- EOF in a literal-index field rejects. -/
theorem satBinCNFPayloadTM2_literal_index_eof_step
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = []) :
    Turing.TM2.stepAux
      (satBinCNFPayloadTM2.m SATBinCNFPayloadLabel.literalIndex)
      none stackState =
      { l := some SATBinCNFPayloadLabel.rejected
        var := none
        stk := Function.update stackState SATBinStack.scratch [] } := by
  simp [satBinCNFPayloadTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- A polarity bit is consumed and the literal counter is decremented next. -/
theorem satBinCNFPayloadTM2_polarity_step
    (bit : Bool) (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = bit :: rest) :
    Turing.TM2.stepAux
      (satBinCNFPayloadTM2.m SATBinCNFPayloadLabel.literalPolarity)
      none stackState =
      { l := some SATBinCNFPayloadLabel.finishLiteral
        var := some bit
        stk := Function.update
          (Function.update stackState SATBinStack.scratch rest)
          SATBinStack.literalData
          (bit :: stackState SATBinStack.literalData) } := by
  cases bit <;> simp [satBinCNFPayloadTM2, Turing.TM2.stepAux, hinput, Function.update]


/-- Once the declared clauses are consumed, a remaining payload bit rejects
instead of being silently accepted as trailing data. -/
theorem satBinCNFPayloadTM2_trailing_bit_rejects_step
    (bit : Bool) (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = bit :: rest) :
    Turing.TM2.stepAux
      (satBinCNFPayloadTM2.m SATBinCNFPayloadLabel.checkTrailing)
      none stackState =
      { l := some SATBinCNFPayloadLabel.rejected
        var := some bit
        stk := Function.update stackState SATBinStack.scratch rest } := by
  simp [satBinCNFPayloadTM2, Turing.TM2.stepAux, hinput, Function.update]

/-- Exhausting the payload after the declared clauses is the only route from
the trailing-data check to the successful terminal label. -/
theorem satBinCNFPayloadTM2_no_trailing_bits_completes_step
    (stackState : SATBinStack → List Bool)
    (hinput : stackState SATBinStack.scratch = []) :
    Turing.TM2.stepAux
      (satBinCNFPayloadTM2.m SATBinCNFPayloadLabel.checkTrailing)
      none stackState =
      { l := some SATBinCNFPayloadLabel.complete
        var := none
        stk := Function.update stackState SATBinStack.scratch [] } := by
  simp [satBinCNFPayloadTM2, Turing.TM2.stepAux, hinput, Function.update]

end IMIA.Complexity
