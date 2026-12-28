import Mathlib
import IMIA.PvsNP.SingleTapeDirectCellCircuit
import IMIA.PvsNP.BooleanCircuitSize

/-!
# D11-R05: sparse semantic-neighborhood circuit compiler

This module enumerates semantic three-cell neighborhoods rather than all
Boolean assignments to the raw per-cell wire interface. Each selected
neighborhood is encoded as a complete signed minterm. Consequently the
compiled formula rejects noncanonical raw assignments, matching the existing
fail-closed direct-interface specification.

The resulting local gate bound is polynomial in the explicit finite
machine-interface cardinalities. It is not, by itself, a bit-complexity
bound in the length of an encoded machine description.
-/

namespace IMIA.PvsNP

/-- Enumerate semantic neighborhoods whose local transition output is true. -/
noncomputable def satisfyingSemanticNeighborhoods
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool) :
    List (LocalNeighborhood Q Γ) :=
  ((Finset.univ : Finset (LocalNeighborhood Q Γ)).toList.filter
    (fun neighborhood =>
      output (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2)
        = true))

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

/-- Compile a local output predicate by enumerating semantic neighborhoods. -/
noncomputable def compileSparseLocalTransitionOutput
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool) :
    BoolCircuit (Fintype.card (PerCellWire Q Γ)) :=
  compileDNF (sparseNeighborhoodMinterms δ output)

/-- The sparse minterms denote exactly the existing direct per-cell
specification on every raw Boolean assignment. -/
theorem sparseNeighborhoodMinterms_correct
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool)
    (assignment : BoolAssignment (Fintype.card (PerCellWire Q Γ))) :
    dnfSatisfied assignment (sparseNeighborhoodMinterms δ output) =
      directPerCellTransitionOutputFunction δ output assignment := by
  classical
  unfold dnfSatisfied sparseNeighborhoodMinterms
  rw [List.any_map]
  unfold satisfyingSemanticNeighborhoods directPerCellTransitionOutputFunction
    perCellAssignmentMatches
  let rows := (Finset.univ : Finset (LocalNeighborhood Q Γ)).toList
  change
    (rows.filter (fun neighborhood =>
      output (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2)
        = true)).any
      (fun neighborhood =>
        termSatisfied assignment
          (assignmentTerm (encodePerCellNeighborhood neighborhood))) =
    rows.any (fun neighborhood =>
      decide (assignment = encodePerCellNeighborhood neighborhood) &&
        output (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2))
  apply Bool.eq_iff_iff.mpr
  constructor
  · intro h
    obtain ⟨neighborhood, hfiltered, hterm⟩ := List.any_eq_true.mp h
    have hparts := List.mem_filter.mp hfiltered
    have houtput :
        output (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2) = true :=
      of_decide_eq_true hparts.2
    have hrows := hparts.1
    have hassignment :=
      (assignment_term_characterizes assignment
        (encodePerCellNeighborhood neighborhood)).mp hterm
    have hmatch : decide
        (assignment = encodePerCellNeighborhood neighborhood) = true := by
      simp [hassignment]
    apply List.any_eq_true.mpr
    refine ⟨neighborhood, hrows, ?_⟩
    simp [hmatch, houtput]
  · intro h
    obtain ⟨neighborhood, hrows, hboth⟩ := List.any_eq_true.mp h
    have hparts :
        decide (assignment = encodePerCellNeighborhood neighborhood) = true ∧
          output (localStepCell δ neighborhood.1 neighborhood.2.1
            neighborhood.2.2) = true := by
      simpa [Bool.and_eq_true] using hboth
    have hfiltered : neighborhood ∈ rows.filter
        (fun row =>
          output (localStepCell δ row.1 row.2.1 row.2.2) = true) :=
      List.mem_filter.mpr ⟨hrows, hparts.2⟩
    have hassignment :
        assignment = encodePerCellNeighborhood neighborhood :=
      of_decide_eq_true hparts.1
    have hterm :
        termSatisfied assignment
          (assignmentTerm (encodePerCellNeighborhood neighborhood)) = true :=
      (assignment_term_characterizes assignment
        (encodePerCellNeighborhood neighborhood)).mpr hassignment
    exact List.any_eq_true.mpr ⟨neighborhood, hfiltered, hterm⟩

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

/-- The sparse compiler has at most one minterm per semantic neighborhood,
and each minterm contains one signed literal per raw input wire. -/
theorem sparseNeighborhoodMinterms_gateCount_le
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool) :
    (compileSparseLocalTransitionOutput δ output).gateCount ≤
      (2 * Fintype.card (PerCellWire Q Γ) + 1) *
        Fintype.card (LocalNeighborhood Q Γ) := by
  classical
  let terms := sparseNeighborhoodMinterms δ output
  have hcount : terms.length ≤ Fintype.card (LocalNeighborhood Q Γ) := by
    calc
      terms.length = (satisfyingSemanticNeighborhoods δ output).length := by
        simp [terms, sparseNeighborhoodMinterms]
      _ ≤ (Finset.univ : Finset (LocalNeighborhood Q Γ)).toList.length := by
        unfold satisfyingSemanticNeighborhoods
        exact List.length_filter_le _ _
      _ = Fintype.card (LocalNeighborhood Q Γ) := by simp
  have htermLength :
      ∀ term ∈ terms, term.length = Fintype.card (PerCellWire Q Γ) := by
    intro term hterm
    change term ∈
      (satisfyingSemanticNeighborhoods δ output).map
        (fun neighborhood =>
          assignmentTerm (encodePerCellNeighborhood neighborhood)) at hterm
    rcases List.mem_map.mp hterm with
      ⟨neighborhood, _hmem, rfl⟩
    simp [assignmentTerm]
  have hsum_aux :
      ∀ xs : List (List (BoolLiteral (Fintype.card (PerCellWire Q Γ)))),
        (∀ term ∈ xs, term.length = Fintype.card (PerCellWire Q Γ)) →
        (xs.map List.length).sum ≤
          xs.length * Fintype.card (PerCellWire Q Γ) := by
    intro xs
    induction xs with
    | nil =>
        intro _hall
        simp
    | cons head tail ih =>
        intro hall
        simp only [List.map_cons, List.sum_cons, List.length_cons]
        have hhead := hall head (by simp)
        have htail : ∀ term ∈ tail,
            term.length = Fintype.card (PerCellWire Q Γ) := by
          intro term hmem
          exact hall term (by simp [hmem])
        have hrest := ih htail
        calc
          head.length + (tail.map List.length).sum
              ≤ Fintype.card (PerCellWire Q Γ) +
                  tail.length * Fintype.card (PerCellWire Q Γ) :=
                Nat.add_le_add hhead.le hrest
          _ = (tail.length + 1) * Fintype.card (PerCellWire Q Γ) := by ring
  have hsum := hsum_aux terms htermLength
  have hgeneric := compileDNF_gateCount_le terms
  calc
    (compileSparseLocalTransitionOutput δ output).gateCount
        = (compileDNF terms).gateCount := by rfl
    _ ≤ 2 * (terms.map List.length).sum + terms.length := hgeneric
    _ ≤ 2 * (terms.length * Fintype.card (PerCellWire Q Γ)) +
          terms.length := by
          exact Nat.add_le_add_right
            (Nat.mul_le_mul_left 2 hsum) _
    _ ≤ 2 * (Fintype.card (LocalNeighborhood Q Γ) *
          Fintype.card (PerCellWire Q Γ)) +
          Fintype.card (LocalNeighborhood Q Γ) := by
          apply Nat.add_le_add
          · exact Nat.mul_le_mul_left 2
              (Nat.mul_le_mul_right _ hcount)
          · exact hcount
    _ = (2 * Fintype.card (PerCellWire Q Γ) + 1) *
          Fintype.card (LocalNeighborhood Q Γ) := by ring

end IMIA.PvsNP
