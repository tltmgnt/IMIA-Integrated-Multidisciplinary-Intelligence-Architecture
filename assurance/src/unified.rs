//! Unified IMIA Ω∞ assurance integration contracts.
//!
//! This module composes existing temporal, evidence, recovery, mathematical,
//! and eventuality subsystems without replacing their authoritative stores.
//! It is deliberately a fail-closed policy layer: a PASS here is a decision
//! over supplied, validated records, not proof that the upstream records are
//! authentic or that external systems executed correctly.

use std::collections::BTreeMap;

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct TemporalObservation {
    pub occurrence_id: String,
    pub event_id: String,
    pub source: String,
    pub sequence: u64,
    pub occurred_at_ms: u64,
    pub observed_at_ms: u64,
    pub payload_sha256: String,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum TemporalDiscrepancy {
    DuplicateOccurrence { occurrence_id: String },
    ConflictingOccurrence { occurrence_id: String },
    SequenceRegression { source: String, previous: u64, current: u64 },
    FutureOccurrence { occurrence_id: String },
    InvalidDigest { occurrence_id: String },
    MissingIdentity { occurrence_id: String },
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct TemporalConsistencyReport {
    pub observations: usize,
    pub consistent: bool,
    pub discrepancies: Vec<TemporalDiscrepancy>,
}

/// Reconcile a batch without rewriting it. Sequence order is checked per source;
/// equal sequence numbers are permitted only for byte-identical occurrence IDs.
pub fn reconcile_temporal(observations: &[TemporalObservation]) -> TemporalConsistencyReport {
    let mut discrepancies = Vec::new();
    let mut seen: BTreeMap<&str, &TemporalObservation> = BTreeMap::new();
    let mut last_sequence: BTreeMap<&str, u64> = BTreeMap::new();

    for item in observations {
        if item.occurrence_id.trim().is_empty() || item.event_id.trim().is_empty()
            || item.source.trim().is_empty() {
            discrepancies.push(TemporalDiscrepancy::MissingIdentity {
                occurrence_id: item.occurrence_id.clone(),
            });
        }
        if item.payload_sha256.len() != 64
            || !item.payload_sha256.bytes().all(|b| b.is_ascii_hexdigit()) {
            discrepancies.push(TemporalDiscrepancy::InvalidDigest {
                occurrence_id: item.occurrence_id.clone(),
            });
        }
        if item.occurred_at_ms > item.observed_at_ms {
            discrepancies.push(TemporalDiscrepancy::FutureOccurrence {
                occurrence_id: item.occurrence_id.clone(),
            });
        }
        if let Some(previous) = seen.get(item.occurrence_id.as_str()) {
            if *previous == item {
                discrepancies.push(TemporalDiscrepancy::DuplicateOccurrence {
                    occurrence_id: item.occurrence_id.clone(),
                });
            } else {
                discrepancies.push(TemporalDiscrepancy::ConflictingOccurrence {
                    occurrence_id: item.occurrence_id.clone(),
                });
            }
        } else {
            seen.insert(item.occurrence_id.as_str(), item);
        }
        if let Some(previous) = last_sequence.get(item.source.as_str()) {
            if item.sequence <= *previous {
                discrepancies.push(TemporalDiscrepancy::SequenceRegression {
                    source: item.source.clone(), previous: *previous, current: item.sequence,
                });
            }
        }
        last_sequence.insert(item.source.as_str(), item.sequence);
    }
    TemporalConsistencyReport {
        observations: observations.len(),
        consistent: discrepancies.is_empty(),
        discrepancies,
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum TechnicalVerification {
    NotRun,
    Verified,
    Failed,
    Inconclusive,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct EvidenceAssessment {
    pub evidence_id: String,
    pub sha256: String,
    pub verification: TechnicalVerification,
    pub verifier: String,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthorizationContext {
    pub actor: String,
    pub role: String,
    pub policy_id: String,
    pub action: String,
    pub now_ms: u64,
    pub expires_at_ms: u64,
    pub policy_allows: bool,
    pub revoked: bool,
    pub independent_of_verifier: bool,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum AuthorizationDecision {
    Authorized { evidence_id: String, actor: String, policy_id: String },
    Denied { reason: &'static str },
}

/// Evidence verification is necessary but never sufficient for authorization.
/// The caller must provide a separate policy decision and actor context.
pub fn authorize_action(
    evidence: &EvidenceAssessment,
    context: &AuthorizationContext,
) -> AuthorizationDecision {
    if evidence.evidence_id.trim().is_empty() || evidence.verifier.trim().is_empty()
        || evidence.sha256.len() != 64
        || !evidence.sha256.bytes().all(|b| b.is_ascii_hexdigit()) {
        return AuthorizationDecision::Denied { reason: "invalid evidence identity or digest" };
    }
    if evidence.verification != TechnicalVerification::Verified {
        return AuthorizationDecision::Denied { reason: "technical evidence is not verified" };
    }
    if context.actor.trim().is_empty() || context.role.trim().is_empty()
        || context.policy_id.trim().is_empty() || context.action.trim().is_empty() {
        return AuthorizationDecision::Denied { reason: "authorization context is incomplete" };
    }
    if context.revoked {
        return AuthorizationDecision::Denied { reason: "authorization is revoked" };
    }
    if context.now_ms >= context.expires_at_ms {
        return AuthorizationDecision::Denied { reason: "authorization has expired" };
    }
    if !context.policy_allows {
        return AuthorizationDecision::Denied { reason: "policy denied the requested action" };
    }
    if !context.independent_of_verifier || context.actor == evidence.verifier {
        return AuthorizationDecision::Denied { reason: "authorizer must be independent of verifier" };
    }
    AuthorizationDecision::Authorized {
        evidence_id: evidence.evidence_id.clone(),
        actor: context.actor.clone(),
        policy_id: context.policy_id.clone(),
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct RecoveryObservation {
    pub recovery_event_id: String,
    pub original_occurrence_id: String,
    pub original_occurred_at_ms: u64,
    pub recovered_at_ms: u64,
    pub recovery_actor: String,
    pub durable_receipt_sha256: String,
}

/// Recovery is a new observation. It cannot backdate or overwrite the original.
pub fn validate_recovery(
    recovery: &RecoveryObservation,
    authorization: &AuthorizationDecision,
) -> Result<(), &'static str> {
    let authorized_actor = match authorization {
        AuthorizationDecision::Authorized { actor, .. } => actor,
        AuthorizationDecision::Denied { .. } => {
            return Err("recovery requires a separate authorization decision");
        }
    };
    if recovery.recovery_event_id.trim().is_empty()
        || recovery.original_occurrence_id.trim().is_empty()
        || recovery.recovery_actor.trim().is_empty() {
        return Err("recovery identities are required");
    }
    if recovery.recovery_actor != *authorized_actor {
        return Err("recovery actor must match the separately authorized actor");
    }
    if recovery.recovered_at_ms < recovery.original_occurred_at_ms {
        return Err("recovery observation cannot predate the original occurrence");
    }
    if recovery.durable_receipt_sha256.len() != 64
        || !recovery.durable_receipt_sha256.bytes().all(|b| b.is_ascii_hexdigit()) {
        return Err("recovery requires a valid durable receipt digest");
    }
    Ok(())
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum AdjudicationStage {
    Verified,
    Failed,
    NotEvaluated,
    Unsupported,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct MathematicalAdjudication {
    pub syntax: AdjudicationStage,
    pub semantics: AdjudicationStage,
    pub certificate: AdjudicationStage,
    pub provenance: AdjudicationStage,
    pub independent_reproduction: AdjudicationStage,
    pub governance: AdjudicationStage,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum MathematicalDisposition {
    Accepted,
    Rejected,
    Inconclusive,
}

/// Typed adjudication prevents a successful parser/checker stage from standing
/// in for certificate verification, provenance, reproduction, or governance.
pub fn adjudicate_mathematical_claim(
    stages: &MathematicalAdjudication,
) -> MathematicalDisposition {
    let all = [stages.syntax, stages.semantics, stages.certificate,
        stages.provenance, stages.independent_reproduction, stages.governance];
    if all.contains(&AdjudicationStage::Failed) {
        MathematicalDisposition::Rejected
    } else if all.iter().all(|s| *s == AdjudicationStage::Verified) {
        MathematicalDisposition::Accepted
    } else {
        MathematicalDisposition::Inconclusive
    }
}

/// Delegate event dispatch to the canonical registry. This adapter intentionally
/// does not maintain a second event-ID inventory or duplicate coverage state.
pub fn eventuality_dispatch(
    binding: Option<&crate::registry::EventualityBinding>,
) -> crate::registry::DispatchDecision {
    crate::registry::dispatch_decision(binding)
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct UnifiedAssuranceReport {
    pub temporal: TemporalConsistencyReport,
    pub authorization: AuthorizationDecision,
    pub mathematical: MathematicalDisposition,
    pub eventuality: crate::registry::DispatchDecision,
    pub accepted: bool,
}

/// Compose subsystem outcomes conservatively. No component can compensate for
/// another component's failure or unknown status.
pub fn compose_assurance(
    temporal: TemporalConsistencyReport,
    authorization: AuthorizationDecision,
    mathematical: MathematicalDisposition,
    eventuality: crate::registry::DispatchDecision,
) -> UnifiedAssuranceReport {
    let accepted = temporal.consistent
        && matches!(authorization, AuthorizationDecision::Authorized { .. })
        && mathematical == MathematicalDisposition::Accepted
        && eventuality == crate::registry::DispatchDecision::Execute;
    UnifiedAssuranceReport { temporal, authorization, mathematical, eventuality, accepted }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn evidence() -> EvidenceAssessment {
        EvidenceAssessment {
            evidence_id: "ev-1".into(), sha256: "a".repeat(64),
            verification: TechnicalVerification::Verified, verifier: "checker-1".into(),
        }
    }
    fn auth() -> AuthorizationContext {
        AuthorizationContext {
            actor: "approver-1".into(), role: "release-approver".into(),
            policy_id: "policy-v1".into(), action: "promote-result".into(),
            now_ms: 10, expires_at_ms: 20, policy_allows: true, revoked: false,
            independent_of_verifier: true,
        }
    }
    fn observation(id: &str, sequence: u64) -> TemporalObservation {
        TemporalObservation {
            occurrence_id: id.into(), event_id: "E001".into(), source: "store-a".into(),
            sequence, occurred_at_ms: 5, observed_at_ms: 6, payload_sha256: "b".repeat(64),
        }
    }

    #[test]
    fn temporal_reconciliation_detects_duplicates_and_sequence_regression() {
        let report = reconcile_temporal(&[observation("o1", 2), observation("o1", 2), observation("o2", 1)]);
        assert!(!report.consistent);
        assert!(report.discrepancies.iter().any(|d| matches!(d, TemporalDiscrepancy::DuplicateOccurrence { .. })));
        assert!(report.discrepancies.iter().any(|d| matches!(d, TemporalDiscrepancy::SequenceRegression { .. })));
    }

    #[test]
    fn evidence_alone_never_authorizes() {
        let mut context = auth();
        context.policy_allows = false;
        assert!(matches!(authorize_action(&evidence(), &context), AuthorizationDecision::Denied { .. }));
    }

    #[test]
    fn verified_evidence_requires_distinct_unrevoked_live_authorizer() {
        assert!(matches!(authorize_action(&evidence(), &auth()), AuthorizationDecision::Authorized { .. }));
        let mut revoked = auth(); revoked.revoked = true;
        assert!(matches!(authorize_action(&evidence(), &revoked), AuthorizationDecision::Denied { .. }));
        let mut same_actor = auth(); same_actor.actor = "checker-1".into();
        assert!(matches!(authorize_action(&evidence(), &same_actor), AuthorizationDecision::Denied { .. }));
        let mut expired = auth(); expired.now_ms = expired.expires_at_ms;
        assert!(matches!(authorize_action(&evidence(), &expired), AuthorizationDecision::Denied { .. }));
    }

    #[test]
    fn recovery_is_a_new_authorized_observation() {
        let decision = authorize_action(&evidence(), &auth());
        let recovery = RecoveryObservation {
            recovery_event_id: "recovery-1".into(), original_occurrence_id: "o1".into(),
            original_occurred_at_ms: 100, recovered_at_ms: 110,
            recovery_actor: "approver-1".into(), durable_receipt_sha256: "c".repeat(64),
        };
        assert_eq!(validate_recovery(&recovery, &decision), Ok(()));
        let mut mismatched_actor = recovery.clone();
        mismatched_actor.recovery_actor = "different-actor".into();
        assert!(validate_recovery(&mismatched_actor, &decision).is_err());
        let denied = AuthorizationDecision::Denied { reason: "no" };
        assert!(validate_recovery(&recovery, &denied).is_err());
    }

    #[test]
    fn mathematical_adjudication_requires_all_typed_stages() {
        let complete = MathematicalAdjudication {
            syntax: AdjudicationStage::Verified, semantics: AdjudicationStage::Verified,
            certificate: AdjudicationStage::Verified, provenance: AdjudicationStage::Verified,
            independent_reproduction: AdjudicationStage::Verified, governance: AdjudicationStage::Verified,
        };
        assert_eq!(adjudicate_mathematical_claim(&complete), MathematicalDisposition::Accepted);
        let mut partial = complete.clone(); partial.provenance = AdjudicationStage::NotEvaluated;
        assert_eq!(adjudicate_mathematical_claim(&partial), MathematicalDisposition::Inconclusive);
    }

    #[test]
    fn eventuality_dispatch_delegates_to_canonical_registry_and_fails_closed() {
        use crate::registry::{CoverageStatus as C, EventualityBinding, MappingStatus, TgaDimension};
        use std::collections::BTreeSet;
        assert_eq!(eventuality_dispatch(None), crate::registry::DispatchDecision::QuarantineUnknown);

        let unmapped = EventualityBinding {
            event_id: "E001".into(), mapping_status: MappingStatus::Unmapped,
            source_component: None, tga_dimensions: BTreeSet::new(),
            transition_guard_ref: None, rust_handler_ref: None, lean_invariant_ref: None,
            test_refs: vec![], recovery_procedure_ref: None, evidence_artifact_refs: vec![],
            tect_x_decision_ref: None, tested_commit: None,
            detection: C::NotImplemented, classification: C::NotImplemented,
            handling: C::NotImplemented, evidence_persistence: C::NotImplemented,
            recovery: C::NotImplemented, governance: C::NotImplemented,
        };
        assert_eq!(eventuality_dispatch(Some(&unmapped)), crate::registry::DispatchDecision::BlockUnmapped);

        let mut verified = unmapped;
        verified.mapping_status = MappingStatus::Verified;
        verified.source_component = Some("assurance::unified".into());
        verified.transition_guard_ref = Some("guard:test".into());
        verified.rust_handler_ref = Some("handler:test".into());
        verified.test_refs = vec!["unified::tests::eventuality_dispatch_delegates_to_canonical_registry_and_fails_closed".into()];
        verified.recovery_procedure_ref = Some("recovery:test".into());
        verified.evidence_artifact_refs = vec!["sha256:test".into()];
        verified.tect_x_decision_ref = Some("tect:test".into());
        verified.tested_commit = Some("a".repeat(40));
        verified.detection = C::Pass; verified.classification = C::Pass;
        verified.handling = C::Pass; verified.evidence_persistence = C::Pass;
        verified.recovery = C::Pass; verified.governance = C::Pass;
        verified.tga_dimensions = [TgaDimension::Evidence, TgaDimension::Governance].into_iter().collect();
        assert_eq!(eventuality_dispatch(Some(&verified)), crate::registry::DispatchDecision::Execute);

        verified.governance = C::NotTested;
        assert_eq!(eventuality_dispatch(Some(&verified)), crate::registry::DispatchDecision::BlockUnverified);
    }
}
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct UnifiedAssuranceReport {
    pub temporal: TemporalConsistencyReport,
    pub authorization: AuthorizationDecision,
    pub mathematical: MathematicalDisposition,
    pub eventuality: EventualityDispatch,
    pub accepted: bool,
}

/// Compose subsystem outcomes conservatively. No component can compensate for
/// another component's failure or unknown status.
pub fn compose_assurance(
    temporal: TemporalConsistencyReport,
    authorization: AuthorizationDecision,
    mathematical: MathematicalDisposition,
    eventuality: EventualityDispatch,
) -> UnifiedAssuranceReport {
    let accepted = temporal.consistent
        && matches!(authorization, AuthorizationDecision::Authorized { .. })
        && mathematical == MathematicalDisposition::Accepted
        && eventuality == EventualityDispatch::Ready;
    UnifiedAssuranceReport { temporal, authorization, mathematical, eventuality, accepted }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn evidence() -> EvidenceAssessment {
        EvidenceAssessment {
            evidence_id: "ev-1".into(), sha256: "a".repeat(64),
            verification: TechnicalVerification::Verified, verifier: "checker-1".into(),
        }
    }
    fn auth() -> AuthorizationContext {
        AuthorizationContext {
            actor: "approver-1".into(), role: "release-approver".into(),
            policy_id: "policy-v1".into(), action: "promote-result".into(),
            now_ms: 10, expires_at_ms: 20, policy_allows: true, revoked: false,
            independent_of_verifier: true,
        }
    }
    fn observation(id: &str, sequence: u64) -> TemporalObservation {
        TemporalObservation {
            occurrence_id: id.into(), event_id: "E001".into(), source: "store-a".into(),
            sequence, occurred_at_ms: 5, observed_at_ms: 6, payload_sha256: "b".repeat(64),
        }
    }

    #[test]
    fn temporal_reconciliation_detects_duplicates_and_sequence_regression() {
        let report = reconcile_temporal(&[observation("o1", 2), observation("o1", 2), observation("o2", 1)]);
        assert!(!report.consistent);
        assert!(report.discrepancies.iter().any(|d| matches!(d, TemporalDiscrepancy::DuplicateOccurrence { .. })));
        assert!(report.discrepancies.iter().any(|d| matches!(d, TemporalDiscrepancy::SequenceRegression { .. })));
    }

    #[test]
    fn evidence_alone_never_authorizes() {
        let mut context = auth();
        context.policy_allows = false;
        assert!(matches!(authorize_action(&evidence(), &context), AuthorizationDecision::Denied { .. }));
    }

    #[test]
    fn verified_evidence_requires_distinct_unrevoked_live_authorizer() {
        assert!(matches!(authorize_action(&evidence(), &auth()), AuthorizationDecision::Authorized { .. }));
        let mut revoked = auth(); revoked.revoked = true;
        assert!(matches!(authorize_action(&evidence(), &revoked), AuthorizationDecision::Denied { .. }));
        let mut same_actor = auth(); same_actor.actor = "checker-1".into();
        assert!(matches!(authorize_action(&evidence(), &same_actor), AuthorizationDecision::Denied { .. }));
        let mut expired = auth(); expired.now_ms = expired.expires_at_ms;
        assert!(matches!(authorize_action(&evidence(), &expired), AuthorizationDecision::Denied { .. }));
    }

    #[test]
    fn recovery_is_a_new_authorized_observation() {
        let decision = authorize_action(&evidence(), &auth());
        let recovery = RecoveryObservation {
            recovery_event_id: "recovery-1".into(), original_occurrence_id: "o1".into(),
            original_occurred_at_ms: 100, recovered_at_ms: 110,
            recovery_actor: "approver-1".into(), durable_receipt_sha256: "c".repeat(64),
        };
        assert_eq!(validate_recovery(&recovery, &decision), Ok(()));
        let mut mismatched_actor = recovery.clone();
        mismatched_actor.recovery_actor = "different-actor".into();
        assert!(validate_recovery(&mismatched_actor, &decision).is_err());
        let denied = AuthorizationDecision::Denied { reason: "no" };
        assert!(validate_recovery(&recovery, &denied).is_err());
    }

    #[test]
    fn mathematical_adjudication_requires_all_typed_stages() {
        let complete = MathematicalAdjudication {
            syntax: AdjudicationStage::Verified, semantics: AdjudicationStage::Verified,
            certificate: AdjudicationStage::Verified, provenance: AdjudicationStage::Verified,
            independent_reproduction: AdjudicationStage::Verified, governance: AdjudicationStage::Verified,
        };
        assert_eq!(adjudicate_mathematical_claim(&complete), MathematicalDisposition::Accepted);
        let mut partial = complete.clone(); partial.provenance = AdjudicationStage::NotEvaluated;
        assert_eq!(adjudicate_mathematical_claim(&partial), MathematicalDisposition::Inconclusive);
    }

    #[test]
    fn eventuality_dispatch_delegates_to_canonical_registry_and_fails_closed() {
        use crate::registry::{CoverageStatus as C, EventualityBinding, MappingStatus, TgaDimension};
        use std::collections::BTreeSet;
        assert_eq!(eventuality_dispatch(None), crate::registry::DispatchDecision::QuarantineUnknown);

        let unmapped = EventualityBinding {
            event_id: "E001".into(), mapping_status: MappingStatus::Unmapped,
            source_component: None, tga_dimensions: BTreeSet::new(),
            transition_guard_ref: None, rust_handler_ref: None, lean_invariant_ref: None,
            test_refs: vec![], recovery_procedure_ref: None, evidence_artifact_refs: vec![],
            tect_x_decision_ref: None, tested_commit: None,
            detection: C::NotImplemented, classification: C::NotImplemented,
            handling: C::NotImplemented, evidence_persistence: C::NotImplemented,
            recovery: C::NotImplemented, governance: C::NotImplemented,
        };
        assert_eq!(eventuality_dispatch(Some(&unmapped)), crate::registry::DispatchDecision::BlockUnmapped);

        let mut verified = unmapped;
        verified.mapping_status = MappingStatus::Verified;
        verified.source_component = Some("assurance::unified".into());
        verified.transition_guard_ref = Some("guard:test".into());
        verified.rust_handler_ref = Some("handler:test".into());
        verified.test_refs = vec!["unified::tests::eventuality_dispatch_delegates_to_canonical_registry_and_fails_closed".into()];
        verified.recovery_procedure_ref = Some("recovery:test".into());
        verified.evidence_artifact_refs = vec!["sha256:test".into()];
        verified.tect_x_decision_ref = Some("tect:test".into());
        verified.tested_commit = Some("a".repeat(40));
        verified.detection = C::Pass; verified.classification = C::Pass;
        verified.handling = C::Pass; verified.evidence_persistence = C::Pass;
        verified.recovery = C::Pass; verified.governance = C::Pass;
        verified.tga_dimensions = [TgaDimension::Evidence, TgaDimension::Governance].into_iter().collect();
        assert_eq!(eventuality_dispatch(Some(&verified)), crate::registry::DispatchDecision::Execute);

        verified.governance = C::NotTested;
        assert_eq!(eventuality_dispatch(Some(&verified)), crate::registry::DispatchDecision::BlockUnverified);
    }

}
