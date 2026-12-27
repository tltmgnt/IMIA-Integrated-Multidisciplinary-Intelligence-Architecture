import Mathlib
import IMIA.PvsNP.TruthTableCircuitCompiler

/-!
# D11-R03: explicit formula-tree gate accounting

These bounds count the actual formula-tree representation used by
BoolCircuit. They do not assume DAG sharing. The final theorem gives a
machine-independent bound in terms of the truth-table width; fixing that
width for a particular machine turns the bound into a machine-dependent
constant.
-/

namespace IMIA.PvsNP

/-- The conjunction fold adds at most one AND gate per listed circuit,
    in addition to the gates already present in its children. -/
theorem gateCount_andAll_le {m : ℕ} (circuits : List (BoolCircuit m)) :
    (BoolCircuit.andAll circuits).gateCount ≤
      (circuits.map BoolCircuit.gateCount).sum + circuits.length := by
  induction circuits with
  | nil => simp [BoolCircuit.andAll, BoolCircuit.gateCount]
  | cons circuit rest ih =>
      simp only [BoolCircuit.andAll, BoolCircuit.gateCount,
        List.map_cons, List.sum_cons, List.length_cons]
      omega

/-- The disjunction fold adds at most one OR gate per listed circuit,
    in addition to the gates already present in its children. -/
theorem gateCount_orAll_le {m : ℕ} (circuits : List (BoolCircuit m)) :
    (BoolCircuit.orAll circuits).gateCount ≤
      (circuits.map BoolCircuit.gateCount).sum + circuits.length := by
  induction circuits with
  | nil => simp [BoolCircuit.orAll, BoolCircuit.gateCount]
  | cons circuit rest ih =>
      simp only [BoolCircuit.orAll, BoolCircuit.gateCount,
        List.map_cons, List.sum_cons, List.length_cons]
      omega

/-- A signed literal compiles to at most one NOT gate. -/
theorem literalCircuit_gateCount_le_one {m : ℕ}
    (literal : BoolLiteral m) :
    (literalCircuit literal).gateCount ≤ 1 := by
  by_cases h : literal.2
  · simp [literalCircuit, h, BoolCircuit.gateCount]
  · simp [literalCircuit, h, BoolCircuit.gateCount]

/-- A term with r literals compiles to at most 2r formula-tree gates:
    at most r NOT gates and at most r-1 AND gates (bounded by r). -/
theorem mintermCircuit_gateCount_le {m : ℕ}
    (term : List (BoolLiteral m)) :
    (mintermCircuit term).gateCount ≤ 2 * term.length := by
  have hsum :
      ((term.map literalCircuit).map BoolCircuit.gateCount).sum ≤
        term.length := by
    induction term with
    | nil => simp
    | cons literal rest ih =>
        simp only [List.map_cons, List.sum_cons, List.length_cons]
        have hlit := literalCircuit_gateCount_le_one literal
        omega
  unfold mintermCircuit
  calc
    (BoolCircuit.andAll (term.map literalCircuit)).gateCount
        ≤ ((term.map literalCircuit).map BoolCircuit.gateCount).sum +
            (term.map literalCircuit).length :=
          gateCount_andAll_le (term.map literalCircuit)
    _ ≤ term.length + term.length := by
          exact Nat.add_le_add hsum (by simp)
    _ = 2 * term.length := by omega

/-- The formula-tree size of an explicit DNF is bounded by two gates per
    literal plus one OR gate per term. -/
theorem compileDNF_gateCount_le {m : ℕ}
    (terms : List (List (BoolLiteral m))) :
    (compileDNF terms).gateCount ≤
      2 * (terms.map List.length).sum + terms.length := by
  have hsum :
      ((terms.map mintermCircuit).map BoolCircuit.gateCount).sum ≤
        2 * (terms.map List.length).sum := by
    induction terms with
    | nil => simp
    | cons term rest ih =>
        simp only [List.map_cons, List.sum_cons]
        have hterm := mintermCircuit_gateCount_le term
        omega
  unfold compileDNF
  calc
    (BoolCircuit.orAll (terms.map mintermCircuit)).gateCount
        ≤ ((terms.map mintermCircuit).map BoolCircuit.gateCount).sum +
            (terms.map mintermCircuit).length :=
          gateCount_orAll_le (terms.map mintermCircuit)
    _ ≤ 2 * (terms.map List.length).sum + terms.length := by
          exact Nat.add_le_add hsum (by simp)

/-- If a DNF has at most 2^m terms and each term has at most m literals,
    its formula-tree compiler output has at most (2m+1)2^m gates. -/
theorem compileDNF_gateCount_le_truth_table_bound {m : ℕ}
    (terms : List (List (BoolLiteral m)))
    (hcount : terms.length ≤ 2 ^ m)
    (hwidth : ∀ term ∈ terms, term.length ≤ m) :
    (compileDNF terms).gateCount ≤ (2 * m + 1) * 2 ^ m := by
  have hcount' := hcount
  clear hcount
  have hlengths : (terms.map List.length).sum ≤ terms.length * m := by
    induction terms with
    | nil => simp
    | cons term rest ih =>
        simp only [List.map_cons, List.sum_cons, List.length_cons]
        have hterm := hwidth term (by simp)
        have hrest : ∀ row ∈ rest, row.length ≤ m := by
          intro row hrow
          exact hwidth row (by simp [hrow])
        have hrestcount : rest.length ≤ 2 ^ m := by
          have hdrop : rest.length ≤ (term :: rest).length := by simp
          omega
        have htail := ih hrest hrestcount
        calc
          term.length + (rest.map List.length).sum
              ≤ m + rest.length * m := Nat.add_le_add hterm htail
          _ = (rest.length + 1) * m := by
                rw [Nat.add_mul, Nat.one_mul]
                omega
  have hgeneric := compileDNF_gateCount_le terms
  have hscaled : terms.length * m ≤ 2 ^ m * m :=
    Nat.mul_le_mul_right m hcount'
  have hscaled' : 2 * (terms.length * m) ≤ 2 * (2 ^ m * m) :=
    Nat.mul_le_mul_left 2 hscaled
  have hsum' : 2 * (terms.map List.length).sum ≤
      2 * (terms.length * m) := Nat.mul_le_mul_left 2 hlengths
  calc
    (compileDNF terms).gateCount
        ≤ 2 * (terms.map List.length).sum + terms.length := hgeneric
    _ ≤ 2 * (terms.length * m) + terms.length :=
      Nat.add_le_add_right hsum' _
    _ ≤ 2 * (2 ^ m * m) + 2 ^ m :=
      Nat.add_le_add hscaled' hcount'
    _ = (2 * m + 1) * 2 ^ m := by ring

/-- A full truth-table DNF has at most 2^m rows, each with m literals;
    hence this formula-tree implementation has an explicit exponential
    upper bound in the variable interface width m. -/
theorem compileTruthTableDNF_gateCount_le {m : ℕ}
    (f : BoolAssignment m → Bool) :
    (compileDNF (satisfyingMinterms f)).gateCount ≤
      (2 * m + 1) * 2 ^ m := by
  apply compileDNF_gateCount_le_truth_table_bound
  · classical
    have hcard :
        (Finset.univ.filter fun term : BoolAssignment m => f term = true).card
          ≤ (Finset.univ : Finset (BoolAssignment m)).card :=
      Finset.card_le_card (Finset.filter_subset _ _)
    simpa [satisfyingMinterms, BoolAssignment, Fintype.card_fun] using hcard
  · intro term hterm
    classical
    unfold satisfyingMinterms at hterm
    simp only [List.mem_map] at hterm
    obtain ⟨assignment, _hmem, rfl⟩ := hterm
    simp [assignmentTerm]

end IMIA.PvsNP
