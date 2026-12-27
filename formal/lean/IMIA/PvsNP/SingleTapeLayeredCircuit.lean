import Mathlib
import IMIA.PvsNP.BooleanCircuit

/-!
# D11-R03: compositional layered Boolean circuit networks

A layer contains one formula circuit for each output wire. Every circuit in
a layer reads the same prior-layer wire vector. The next layer reads the
previous layer's output vector, so prior computations are referenced by wire
index rather than substituted into later formula trees.

This is the finite, compositional representation needed before instantiating
the single-tape transition at every tape position and time. The gate count
sums the local formula gates across layers; it does not expand earlier layers
by repeated substitution. This module is a generic network representation,
not yet the machine-specific finite-window unrolling theorem.
-/

namespace IMIA.PvsNP

/-- One synchronous circuit layer: each output wire is computed from the
    complete wire vector of the preceding layer. -/
structure CircuitLayer (m : ℕ) where
  outputs : Fin m → BoolCircuit m

/-- Evaluate every output circuit against one shared input-wire vector. -/
def CircuitLayer.eval {m : ℕ} (layer : CircuitLayer m)
    (input : BoolAssignment m) : BoolAssignment m :=
  fun wire => (layer.outputs wire).eval input

/-- Count the formula gates instantiated in this layer. Earlier-layer
    outputs are input wires and are not recursively expanded here. -/
def CircuitLayer.gateCount {m : ℕ} (layer : CircuitLayer m) : ℕ :=
  ∑ wire : Fin m, (layer.outputs wire).gateCount

/-- Execute a finite sequence of synchronous circuit layers. -/
def runCircuitLayers {m : ℕ} :
    List (CircuitLayer m) → BoolAssignment m → BoolAssignment m
  | [], input => input
  | layer :: rest, input =>
      runCircuitLayers rest (layer.eval input)

/-- The gate count of a layered network is the sum of its layer-local
    formula gate counts. No prior layer is expanded by substitution. -/
def circuitLayersGateCount {m : ℕ}
    (layers : List (CircuitLayer m)) : ℕ :=
  (layers.map CircuitLayer.gateCount).sum

/-- Appending layers is compositional: the left network runs first and its
    output wire vector becomes the right network's input wire vector. -/
theorem runCircuitLayers_append {m : ℕ}
    (left right : List (CircuitLayer m)) (input : BoolAssignment m) :
    runCircuitLayers (left ++ right) input =
      runCircuitLayers right (runCircuitLayers left input) := by
  induction left generalizing input with
  | nil => rfl
  | cons layer rest ih =>
      simp [runCircuitLayers, ih]

/-- Layered network gate accounting is additive under concatenation. -/
theorem circuitLayersGateCount_append {m : ℕ}
    (left right : List (CircuitLayer m)) :
    circuitLayersGateCount (left ++ right) =
      circuitLayersGateCount left + circuitLayersGateCount right := by
  simp [circuitLayersGateCount, List.map_append]

/-- A one-layer network evaluates exactly as its layer evaluator. -/
theorem runCircuitLayers_singleton {m : ℕ}
    (layer : CircuitLayer m) (input : BoolAssignment m) :
    runCircuitLayers [layer] input = layer.eval input := by
  rfl

end IMIA.PvsNP
