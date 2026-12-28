import Mathlib
import IMIA.PvsNP.SingleTapeDirectCellCircuit
import IMIA.PvsNP.BooleanCircuitSize

/-!
# D11-R05: sparse semantic-neighborhood circuit compiler

The previous direct local compiler enumerates all Boolean assignments to
the raw wire interface. This compiler instead enumerates only semantic
three-cell neighborhoods. There are |TMCell|^3 such neighborhoods, while
the raw interface has 3 * (|Q| + |Γ|) wires.

Each semantic neighborhood is encoded as a complete signed minterm. Thus
the resulting circuit still rejects noncanonical/invalid wire assignments,
but its construction enumerates semantic rows rather than all 2^m Boolean
assignments. The gate bound is polynomial in the explicit finite machine
interface cardinalities.

This is a local compiler result. A uniform bit-cost bound for parsing and
compiling an encoded machine description, and the full machine-to-circuit
acceptance theorem, remain separate obligations.
-/

namespace IMIA.PvsNP

/-- Enumerate only semantic neighborhoods whose local transition output
satisfies the requested output predicate. -/
noncomputable def satisfyingSemanticNeighborhoods
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool) :
    List (LocalNeighborhood Q Γ) :=
  ((Finset.univ.filter fun neighborhood : LocalNeighborhood Q Γ =>
    output (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2)
      = true).toList)

/-- Encode each selected semantic neighborhood as the complete signed
minterm of its canonical raw per-cell one-hot assignment. -/
noncomputable def sparseNeighborhoodMinterms
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool) :
    List (List (BoolLiteral (Fintype.card (PerCellWire Q Γ)))) :=
  (satisfyingSemanticNeighborhoods δ output).map
    (fun neighborhood =>
      assignmentTerm (encodePerCellNeighborhood neighborhood))

/-- Compile a local output predicate by enumerating semantic neighborhoods,
not all Boolean assignments to the raw input wires. -/
noncomputable def compileSparseLocalTransitionOutput
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool) :
    BoolCircuit (Fintype.card (PerCellWire Q Γ)) :=
  compileDNF (sparseNeighborhoodMinterms δ output)

/-- The sparse minterm list has exactly the same semantics as the existing
direct per-cell transition specification, including fail-closed behavior
on noncanonical wire assignments. -/
theorem sparseNeighborhoodMinterms_correct
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool)
    (assignment : BoolAssignment (Fintype.card (PerCellWire Q Γ))) :
    dnfSatisfied assignment (sparseNeighborhoodMinterms δ output) =
      directPerCellTransitionOutputFunction δ output assignment := by
  classical
  apply Bool.eq_iff_iff.mpr
  constructor
  · intro h
    obtain ⟨neighborhood, hmem, hterm⟩ := List.any_eq_true.mp h
    have hfiltered :
        neighborhood ∈ Finset.univ.filter
          (fun row : LocalNeighborhood Q Γ =>
            output (localStepCell δ row.1 row.2.1 row.2.2) = true) := by
      exact Finset.mem_toList.mp (by
        simpa [satisfyingSemanticNeighborhoods] using hmem)
    have houtput := (Finset.mem_filter.mp hfiltered).2
    have hassignment :=
      (assignment_term_characterizes assignment
        (encodePerCellNeighborhood neighborhood)).mp hterm
    apply List.any_eq_true.mpr
    refine ⟨neighborhood, Finset.mem_toList.mpr (Finset.mem_univ _), ?_⟩
    simp [directPerCellTransitionOutputFunction,
      perCellAssignmentMatches, hassignment, houtput]
  · intro h
    obtain ⟨neighborhood, hmem, hboth⟩ := List.any_eq_true.mp h
    have hparts := Bool.and_eq_true.mp hboth
    have hassignment : assignment = encodePerCellNeighborhood neighborhood :=
      of_decide_eq_true hparts.1
    have houtput :
        output (localStepCell δ neighborhood.1 neighborhood.2.1
          neighborhood.2.2) = true := hparts.2
    have hfiltered :
        neighborhood ∈ Finset.univ.filter
          (fun row : LocalNeighborhood Q Γ =>
            output (localStepCell δ row.1 row.2.1 row.2.2) = true) :=
      Finset.mem_filter.mpr ⟨Finset.mem_univ _, houtput⟩
    apply List.any_eq_true.mpr
    refine ⟨neighborhood,
      Finset.mem_toList.mpr (by
        simpa [satisfyingSemanticNeighborhoods] using hfiltered), ?_⟩
    exact (assignment_term_characterizes assignment
      (encodePerCellNeighborhood neighborhood)).mpr hassignment

/-- The sparse compiler computes the exact direct local-transition
specification for every raw Boolean assignment. -/
theorem compileSparseLocalTransitionOutput_correct
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool)
    (assignment : BoolAssignment (Fintype.card (PerCellWire Q Γ))) :
    (compileSparseLocalTransitionOutput δ output).eval assignment =
      directPerCellTransitionOutputFunction δ output assignment := by
  rw [compileSparseLocalTransitionOutput, eval_compileDNF]
  exact sparseNeighborhoodMinterms_correct δ output assignment

/-- The sparse semantic compiler uses at most one minterm per semantic
three-cell neighborhood, and every minterm contains exactly one signed
literal for each raw input wire. -/
theorem sparseNeighborhoodMinterms_gateCount_le
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool) :
    (compileSparseLocalTransitionOutput δ output).gateCount ≤
      (2 * Fintype.card (PerCellWire Q Γ) + 1) *
        Fintype.card (LocalNeighborhood Q Γ) := by
  classical
  let terms := sparseNeighborhoodMinterms δ output
  have hgeneric := compileDNF_gateCount_le terms
  have hcount : terms.length ≤ Fintype.card (LocalNeighborhood Q Γ) := by
    simp [terms, sparseNeighborhoodMinterms,
      satisfyingSemanticNeighborhoods, List.length_map,
      Finset.length_toList]
    exact Finset.card_filter_le
  have htermLength :
      ∀ term ∈ terms, term.length = Fintype.card (PerCellWire Q Γ) := by
    intro term hterm
    simp only [terms, sparseNeighborhoodMinterms,
      satisfyingSemanticNeighborhoods, List.mem_map] at hterm
    obtain ⟨neighborhood, _hmem, rfl⟩ := hterm
    simp [assignmentTerm]
  have hsum :
      (terms.map List.length).sum ≤
        terms.length * Fintype.card (PerCellWire Q Γ) := by
    induction terms with
    | nil => simp
    | cons term rest ih =>
        simp only [List.map_cons, List.sum_cons, List.length_cons]
        have hhead : term.length = Fintype.card (PerCellWire Q Γ) :=
          htermLength term (by simp)
        have htail : ∀ row ∈ rest,
            row.length = Fintype.card (PerCellWire Q Γ) := by
          intro row hrow
          exact htermLength row (by simp [hrow])
        have hrest := ih htail
        omega
  calc
    (compileSparseLocalTransitionOutput δ output).gateCount
        = (compileDNF terms).gateCount := by
            rfl
    _ ≤ 2 * (terms.map List.length).sum + terms.length := hgeneric
    _ ≤ 2 * (terms.length * Fintype.card (PerCellWire Q Γ)) +
          terms.length := by omega
    _ ≤ 2 * (Fintype.card (LocalNeighborhood Q Γ) *
          Fintype.card (PerCellWire Q Γ)) +
          Fintype.card (LocalNeighborhood Q Γ) := by
            exact Nat.add_le_add
              (Nat.mul_le_mul_left 2
                (Nat.mul_le_mul_right _
                  (show terms.length ≤
                    Fintype.card (LocalNeighborhood Q Γ) from hcount)))
              hcount
    _ = (2 * Fintype.card (PerCellWire Q Γ) + 1) *
          Fintype.card (LocalNeighborhood Q Γ) := by ring

end IMIA.PvsNP
