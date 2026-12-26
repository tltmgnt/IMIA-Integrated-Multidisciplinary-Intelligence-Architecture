import Mathlib

namespace IMIA.EIRE

inductive EventState where
  | detected | classified | contained | investigating
  | recovering | verifying | closed | rejected
  deriving DecidableEq, Repr

def transitionAllowed : EventState → EventState → Bool
  | .detected, .classified => true
  | .detected, .contained => true
  | .detected, .rejected => true
  | .classified, .contained => true
  | .classified, .investigating => true
  | .classified, .rejected => true
  | .contained, .investigating => true
  | .contained, .recovering => true
  | .investigating, .recovering => true
  | .investigating, .rejected => true
  | .investigating, .contained => true
  | .recovering, .verifying => true
  | .recovering, .contained => true
  | .verifying, .closed => true
  | .verifying, .recovering => true
  | .verifying, .contained => true
  | _, _ => false

def stateAllowedFor (severity : Nat) (hasContainmentEvidence : Bool) (state : EventState) : Bool :=
  if severity >= 4 then
    state != .classified && state != .rejected &&
      (state == .detected || hasContainmentEvidence)
  else true

def transitionAllowedFor (severity : Nat) (previous next : EventState)
    (hasContainmentEvidence : Bool) : Bool :=
  stateAllowedFor severity hasContainmentEvidence previous &&
    stateAllowedFor severity hasContainmentEvidence next &&
    (if severity >= 4 && previous == .detected then next == .contained
     else transitionAllowed previous next)

def mayClose : EventState → Bool → Bool
  | .verifying, hasVerificationEvidence => hasVerificationEvidence
  | _, _ => false

def mayPromoteClaim
    (evidenceVerified independentReview humanAuthorized noCriticalEvents : Bool) : Bool :=
  evidenceVerified && independentReview && humanAuthorized && noCriticalEvents

def mayExecuteExternalAction (authorized : Bool) : Bool := authorized

theorem critical_detected_event_must_be_contained (next : EventState) :
    transitionAllowedFor 4 .detected next true = (next == .contained) := by
  simp [transitionAllowedFor, stateAllowedFor]

theorem critical_event_can_enter_containment :
    transitionAllowedFor 5 .detected .contained true = true := by
  simp [transitionAllowedFor]

theorem critical_event_cannot_skip_containment :
    transitionAllowedFor 5 .detected .classified false = false := by
  simp [transitionAllowedFor, stateAllowedFor]

theorem critical_classified_state_is_invalid :
    stateAllowedFor 4 false .classified = false := by
  simp [stateAllowedFor]

theorem critical_rejected_state_is_invalid :
    stateAllowedFor 5 false .rejected = false := by
  simp [stateAllowedFor]

theorem critical_advanced_state_requires_containment_evidence :
    stateAllowedFor 5 false .investigating = false := by
  simp [stateAllowedFor]

theorem closed_state_is_terminal (next : EventState) :
    transitionAllowed .closed next = false := by
  cases next <;> rfl

theorem rejected_state_is_terminal (next : EventState) :
    transitionAllowed .rejected next = false := by
  cases next <;> rfl

theorem closure_requires_verification (state : EventState) :
    mayClose state false = false := by
  cases state <;> rfl

theorem claim_promotion_requires_human_authorization
    (evidenceVerified independentReview noCriticalEvents : Bool) :
    mayPromoteClaim evidenceVerified independentReview false noCriticalEvents = false := by
  simp [mayPromoteClaim]

theorem claim_promotion_requires_verified_evidence
    (independentReview humanAuthorized noCriticalEvents : Bool) :
    mayPromoteClaim false independentReview humanAuthorized noCriticalEvents = false := by
  simp [mayPromoteClaim]

theorem claim_promotion_requires_independent_review
    (evidenceVerified humanAuthorized noCriticalEvents : Bool) :
    mayPromoteClaim evidenceVerified false humanAuthorized noCriticalEvents = false := by
  simp [mayPromoteClaim]

theorem unauthorized_external_action_is_impossible :
    mayExecuteExternalAction false = false := rfl

end IMIA.EIRE
