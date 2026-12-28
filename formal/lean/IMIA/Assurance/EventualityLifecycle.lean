import Mathlib

/-!
# IMIA Ω∞ eventuality lifecycle safety specification

This file specifies a small lifecycle transition relation and evidence-bound
acceptance guard. It does not prove correspondence with the Rust implementation,
the JSON schemas, or any deployed event store.
-/

namespace IMIA.Assurance

inductive EventState where
  | created
  | inputValidated
  | executing
  | outcomeCaptured
  | independentlyVerified
  | independentlyReproduced
  | governed
  | closedAccepted
  | closedRejected
  | closedInconclusive
  | superseded
  | archived
  | invalid
  | error
  | timeout
  | cancelled
  | interrupted
  | resourceLimit
  | unverified
  | quarantined
  | disputed
  | blocked
  | recoveryRequired
  | inconclusive
  | furtherTesting
  deriving DecidableEq, Repr

inductive EventTransition : EventState → EventState → Prop where
  | createdValidated : EventTransition .created .inputValidated
  | createdInvalid : EventTransition .created .invalid
  | createdCancelled : EventTransition .created .cancelled
  | validatedExecuting : EventTransition .inputValidated .executing
  | validatedInvalid : EventTransition .inputValidated .invalid
  | executingCaptured : EventTransition .executing .outcomeCaptured
  | executingError : EventTransition .executing .error
  | executingTimeout : EventTransition .executing .timeout
  | executingCancelled : EventTransition .executing .cancelled
  | executingInterrupted : EventTransition .executing .interrupted
  | executingResourceLimit : EventTransition .executing .resourceLimit
  | capturedVerified : EventTransition .outcomeCaptured .independentlyVerified
  | capturedUnverified : EventTransition .outcomeCaptured .unverified
  | capturedQuarantined : EventTransition .outcomeCaptured .quarantined
  | capturedInconclusive : EventTransition .outcomeCaptured .inconclusive
  | verifiedReproduced : EventTransition .independentlyVerified .independentlyReproduced
  | verifiedGoverned : EventTransition .independentlyVerified .governed
  | reproducedGoverned : EventTransition .independentlyReproduced .governed
  | governedAccepted : EventTransition .governed .closedAccepted
  | governedRejected : EventTransition .governed .closedRejected
  | governedInconclusive : EventTransition .governed .closedInconclusive
  | governedSuperseded : EventTransition .governed .superseded
  | governedArchived : EventTransition .governed .archived

def isException : EventState → Bool
  | .invalid | .error | .timeout | .cancelled | .interrupted | .resourceLimit
  | .unverified | .quarantined | .disputed | .blocked | .recoveryRequired
  | .inconclusive | .furtherTesting => true
  | _ => false

def isSuccessfulTerminal (state : EventState) : Bool :=
  state == .closedAccepted

/-- Acceptance requires the governed state, independent verification,
independent reproduction, and an explicit authorization decision. -/
def acceptanceGuard (state : EventState) (verified reproduced authorized : Bool) : Bool :=
  decide (state = .governed) && verified && reproduced && authorized

theorem acceptance_guard_sound
    (state : EventState) (verified reproduced authorized : Bool)
    (h : acceptanceGuard state verified reproduced authorized = true) :
    state = .governed ∧ verified = true ∧ reproduced = true ∧ authorized = true := by
  have hOuter := Bool.and_eq_true.mp h
  have hMiddle := Bool.and_eq_true.mp hOuter.1
  have hInner := Bool.and_eq_true.mp hMiddle.1
  exact ⟨of_decide_eq_true hInner.1, hInner.2, hMiddle.2, hOuter.2⟩

theorem no_direct_created_acceptance :
    ¬ EventTransition .created .closedAccepted := by
  intro h
  cases h

theorem exception_is_not_successful_terminal
    (state : EventState) (h : isException state = true) :
    isSuccessfulTerminal state = false := by
  cases state <;> simp [isException, isSuccessfulTerminal] at *

end IMIA.Assurance
