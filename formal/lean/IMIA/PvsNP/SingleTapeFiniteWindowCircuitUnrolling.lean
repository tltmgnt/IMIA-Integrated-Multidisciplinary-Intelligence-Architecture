import Mathlib
import IMIA.PvsNP.SingleTapeFiniteWindowGlobalCircuitLayerSize
import IMIA.PvsNP.SingleTapeMultiLayerWindowCorrespondence

/-!
# D11-R04: time-unrolled finite-window circuit simulation

A finite-window transition is already represented as one synchronous
CircuitLayer. This module repeats that same layer for a finite horizon and
proves that evaluating the resulting layered network agrees with iterating
the finite-window machine semantics on the canonical one-hot assignment.

The theorem is conditional on the designated boundary cell being headless,
because the one-layer semantic correspondence has that hypothesis. It does
not itself derive boundary safety from initial conditions, prove a uniform
machine-to-circuit generator, or establish an unrestricted polynomial-time
simulation.
-/

namespace IMIA.PvsNP

/-- The time-unrolled network consisting of one copy of the global
finite-window transition layer per time step. -/
noncomputable def compileFiniteWindowCircuitLayers
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width : ℕ) (horizon : ℕ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ) :
    List (CircuitLayer (Fintype.card (FiniteWindowWire width Q Γ))) :=
  List.replicate horizon
    (compileFiniteWindowGlobalCircuitLayer width δ blank)

/-- The repeated global circuit layer computes exactly the repeated
finite-window transition on canonical assignments. -/
theorem runFiniteWindowCircuitLayers_eq_encode_iterate
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width horizon : ℕ) (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (hblank : blank.head = none)
    (cells : Fin width → TMCell Q Γ) :
    runCircuitLayers
      (compileFiniteWindowCircuitLayers width horizon δ blank)
      (encodeFiniteWindowAssignment width cells) =
    encodeFiniteWindowAssignment width
      (iterateFiniteWindow width δ blank horizon cells) := by
  induction horizon generalizing cells with
  | zero =>
      rfl
  | succ horizon ih =>
      simp only [compileFiniteWindowCircuitLayers, List.replicate_succ,
        iterateFiniteWindow]
      rw [runCircuitLayers_append]
      simp only [runCircuitLayers_singleton]
      -- The first horizon layers run on the original input. The
      -- final layer then performs the successor transition. Applying the
      -- induction hypothesis to an already-stepped tape would shift the
      -- semantic state by one transition.
      have hprevious := ih cells
      rw [hprevious]
      funext index
      exact compileFiniteWindowGlobalCircuitLayer_eval
        width δ blank hblank
        (iterateFiniteWindow width δ blank horizon cells) index

/-- The unrolled layered-network gate count is the horizon multiplied by
the proved one-layer aggregate bound. This is a compositional sum: prior
layers remain wire references rather than being expanded into formula trees. -/
theorem compileFiniteWindowCircuitLayers_gateCount_le
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width horizon : ℕ) (δ : TMTransition Q Γ) (blank : TMCell Q Γ) :
    circuitLayersGateCount
      (compileFiniteWindowCircuitLayers width horizon δ blank) ≤
      horizon *
        (Fintype.card (FiniteWindowWire width Q Γ) *
          finiteWindowLocalGateBound (Q := Q) (Γ := Γ)) := by
  induction horizon with
  | zero =>
      simp [compileFiniteWindowCircuitLayers, circuitLayersGateCount]
  | succ horizon ih =>
      simp only [compileFiniteWindowCircuitLayers, List.replicate_succ,
        circuitLayersGateCount, List.map_append, List.sum_append]
      rw [compileFiniteWindowGlobalCircuitLayer_gateCount_le]
      omega

end IMIA.PvsNP
