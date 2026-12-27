import IMIA.PvsNP.BooleanCircuit

/-!
# D11-R03: compositional Boolean circuit substitution

A local circuit can be connected to a larger input interface by replacing
each local input wire with a circuit over the larger interface. This is the
basic operation needed to connect a three-cell neighborhood circuit to
global finite-window configuration wires. The evaluator theorem states the
exact semantic substitution law.

This module does not yet define the finite-window wire-index map or prove
the resulting machine-specific layer correspondence.
-/

namespace IMIA.PvsNP

/-- Replace every input wire of a circuit by a circuit over a new interface.
    Gates are preserved compositionally; no earlier circuit is expanded
    more than once at each occurrence in the formula tree. -/
def BoolCircuit.substitute {m n : ℕ} :
    BoolCircuit m → (Fin m → BoolCircuit n) → BoolCircuit n
  | .input wire, replacements => replacements wire
  | .const value, _ => .const value
  | .neg circuit, replacements =>
      .neg (BoolCircuit.substitute circuit replacements)
  | .conj left right, replacements =>
      .conj (BoolCircuit.substitute left replacements)
        (BoolCircuit.substitute right replacements)
  | .disj left right, replacements =>
      .disj (BoolCircuit.substitute left replacements)
        (BoolCircuit.substitute right replacements)

/-- Evaluation commutes exactly with circuit substitution: the substituted
    circuit over the new interface is equivalent to evaluating the original
    circuit on the vector of replacement-circuit outputs. -/
theorem BoolCircuit.eval_substitute {m n : ℕ}
    (circuit : BoolCircuit m)
    (replacements : Fin m → BoolCircuit n)
    (assignment : BoolAssignment n) :
    (BoolCircuit.substitute circuit replacements).eval assignment =
      circuit.eval (fun wire => (replacements wire).eval assignment) := by
  induction circuit generalizing replacements assignment with
  | input wire =>
      rfl
  | const value =>
      rfl
  | neg inner ih =>
      simp [BoolCircuit.substitute, BoolCircuit.eval, ih]
  | conj left right ihLeft ihRight =>
      simp [BoolCircuit.substitute, BoolCircuit.eval, ihLeft, ihRight]
  | disj left right ihLeft ihRight =>
      simp [BoolCircuit.substitute, BoolCircuit.eval, ihLeft, ihRight]

/-- Substituting the identity input circuit leaves a circuit unchanged. -/
theorem BoolCircuit.substitute_inputs {m : ℕ}
    (circuit : BoolCircuit m) :
    BoolCircuit.substitute circuit (fun wire => BoolCircuit.input wire) =
      circuit := by
  induction circuit with
  | input wire => rfl
  | const value => rfl
  | neg inner ih => simp [BoolCircuit.substitute, ih]
  | conj left right ihLeft ihRight =>
      simp [BoolCircuit.substitute, ihLeft, ihRight]
  | disj left right ihLeft ihRight =>
      simp [BoolCircuit.substitute, ihLeft, ihRight]

end IMIA.PvsNP
