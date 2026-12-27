import Mathlib
import IMIA.PvsNP.BooleanDNFCompiler

/-!
# D11-R03: finite truth-table enumeration and circuit compilation

This module connects a finite truth-table specification to the explicit
DNF-list compiler. It deliberately uses a formula tree, not a DAG. The
enumeration is finite and may be exponential in the input width.
-/

namespace IMIA.PvsNP

/-- Encode an assignment as the complete list of its signed input literals. -/
def assignmentTerm {m : ℕ} (term : BoolAssignment m) :
    List (BoolLiteral m) :=
  List.ofFn (fun i : Fin m => (i, term i))

/-- Enumerate exactly those Boolean assignments accepted by a local function,
    then encode each assignment as one positive minterm.

    Finset.toList uses classical choice, so this definition is noncomputable.
    The resulting list is nevertheless finite and has no duplicate rows. -/
noncomputable def satisfyingMinterms {m : ℕ} (f : BoolAssignment m → Bool) :
    List (List (BoolLiteral m)) :=
  ((Finset.univ.filter fun term : BoolAssignment m => f term = true).toList)
    |>.map assignmentTerm

/-- Every assignment satisfies the minterm that records its own wire values. -/
theorem assignment_satisfies_own_term {m : ℕ}
    (assignment : BoolAssignment m) :
    termSatisfied assignment (assignmentTerm assignment) = true := by
  classical
  simp [termSatisfied, assignmentTerm, literalSatisfied]

/-- A complete assignment minterm is satisfied only by that assignment. -/
theorem assignment_term_characterizes {m : ℕ}
    (assignment term : BoolAssignment m) :
    termSatisfied assignment (assignmentTerm term) = true ↔
      assignment = term := by
  classical
  constructor
  · intro h
    funext i
    have hi : (i, term i) ∈ assignmentTerm term := by
      exact List.mem_ofFn.mpr ⟨i, rfl⟩
    have hLiteral := (List.all_eq_true.mp h) (i, term i) hi
    simpa [literalSatisfied] using hLiteral
  · rintro rfl
    exact assignment_satisfies_own_term assignment

/-- The finite satisfying-minterm list denotes exactly the original Boolean
    function, before circuit compilation. -/
theorem satisfyingMinterms_correct {m : ℕ}
    (f : BoolAssignment m → Bool) (assignment : BoolAssignment m) :
    dnfSatisfied assignment (satisfyingMinterms f) = f assignment := by
  classical
  simp [dnfSatisfied, satisfyingMinterms, List.any_map,
    Finset.mem_toList, assignment_term_characterizes]

/-- Compiling all satisfying truth-table rows yields a formula with exactly
    the same Boolean function. -/
theorem compileTruthTableDNF_correct {m : ℕ}
    (f : BoolAssignment m → Bool) (assignment : BoolAssignment m) :
    (compileDNF (satisfyingMinterms f)).eval assignment = f assignment := by
  rw [eval_compileDNF]
  exact satisfyingMinterms_correct f assignment

end IMIA.PvsNP
