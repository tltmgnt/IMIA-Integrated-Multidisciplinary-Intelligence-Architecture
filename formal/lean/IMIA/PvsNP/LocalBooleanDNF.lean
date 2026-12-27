import Mathlib

/-!
# D11-R03: finite local Boolean transition functions

This module proves a truth-table/DNF representation theorem for any fixed
finite Boolean input and output interface. It is a reusable local-function
lemma for a machine-to-circuit construction.

It does not define a gate-level circuit DAG, prove a gate-count bound, encode
a Turing-machine configuration, or establish that a particular local
transition table preserves machine configurations.
-/

namespace IMIA.PvsNP

/-- An input assignment to a fixed finite collection of Boolean wires. -/
abbrev BoolAssignment (m : ℕ) := Fin m → Bool

/-- A truth-table term matches an input assignment wire by wire. -/
def DNFMatches {m : ℕ} (input term : BoolAssignment m) : Prop :=
  ∀ i, input i = term i

/-- The positive minterms of a Boolean function, interpreted semantically. -/
def TruthTableDNF {m : ℕ}
    (f : BoolAssignment m → Bool) (input : BoolAssignment m) : Prop :=
  ∃ term : BoolAssignment m, f term = true ∧ DNFMatches input term

/-- The truth-table DNF accepts exactly the inputs on which f is true. -/
theorem truth_table_dnf_correct {m : ℕ}
    (f : BoolAssignment m → Bool) (input : BoolAssignment m) :
    TruthTableDNF f input ↔ f input = true := by
  constructor
  · rintro ⟨term, hterm, hmatch⟩
    have hEq : term = input := funext fun i => (hmatch i).symm
    simpa [hEq] using hterm
  · intro hinput
    exact ⟨input, hinput, fun _ => rfl⟩

/-- Every output bit of a finite local Boolean update has an exact DNF
    truth-table representation. -/
theorem local_update_output_has_truth_table_dnf
    {m r : ℕ}
    (update : BoolAssignment m → (Fin r → Bool))
    (input : BoolAssignment m) (output : Fin r) :
    TruthTableDNF (fun term => update term output) input ↔
      update input output = true := by
  exact truth_table_dnf_correct (fun term => update term output) input

/-- A vector-valued local update is determined coordinatewise by its
    truth-table outputs. -/
theorem local_update_extensionality
    {m r : ℕ}
    (update₁ update₂ : BoolAssignment m → (Fin r → Bool))
    (h : ∀ input output, update₁ input output = update₂ input output) :
    update₁ = update₂ := by
  funext input output
  exact h input output

end IMIA.PvsNP
