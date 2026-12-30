//! Adapter from the ALR-local eventuality inventory to IMIA's existing Rust event journal.
//!
//! ALR-EVT identifiers are component-local, not canonical E001-E160 identifiers.
//! Until a reviewed mapping exists, every occurrence is persisted as UNCLASSIFIED;
//! the local identifier is retained in the event type and evidence references.
use crate::eventuality::{
    EventJournal, EventRecord, GovernanceDecision, LifecycleState, Severity, VerificationStatus,
};

#[derive(Clone, Debug)]
pub struct AlrEventualityOccurrence {
    pub record_id: String,
    pub local_event_id: String,
    pub event_type: String,
    pub occurred_at: String,
    pub source_component: String,
    pub input_digest: Option<String>,
    pub artifact_digests: Vec<String>,
    pub previous_state: Option<LifecycleState>,
    pub proposed_state: LifecycleState,
    pub evidence_refs: Vec<String>,
    pub verification_status: VerificationStatus,
    pub severity: Severity,
    pub recovery_action: String,
    pub governance_decision: GovernanceDecision,
    pub commit_sha: Option<String>,
    pub curriculum_reference: Option<String>,
    pub supersedes: Option<String>,
}

impl AlrEventualityOccurrence {
    /// Convert a local ALR occurrence without inventing a canonical E001-E160 mapping.
    pub fn into_event_record(self) -> Result<EventRecord, String> {
        if self.local_event_id.trim().is_empty() {
            return Err("ALR local_event_id is required".into());
        }
        if self.event_type.trim().is_empty() {
            return Err("ALR event_type is required".into());
        }
        let mut evidence_refs = self.evidence_refs;
        let encoded_local_id = self.local_event_id.as_bytes().iter()
            .map(|byte| format!("{byte:02x}"))
            .collect::<String>();
        evidence_refs.push(format!("alr-local-event-id-utf8-hex:{encoded_local_id}"));
        let record = EventRecord {
            record_id: self.record_id,
            event_id: "UNCLASSIFIED".into(),
            event_type: format!("ALR_EVENTUALITY:{}:{}", self.local_event_id, self.event_type),
            experiment_id: None,
            claim_id: None,
            occurred_at: self.occurred_at,
            source_component: self.source_component,
            input_digest: self.input_digest,
            artifact_digests: self.artifact_digests,
            previous_state: self.previous_state,
            proposed_state: self.proposed_state,
            evidence_refs,
            verification_status: self.verification_status,
            severity: self.severity,
            recovery_action: self.recovery_action,
            governance_decision: self.governance_decision,
            commit_sha: self.commit_sha,
            curriculum_reference: self.curriculum_reference,
            supersedes: self.supersedes,
        };
        record.validate()?;
        Ok(record)
    }
}

/// Append an ALR occurrence to the existing EventJournal; no parallel store is created.
pub fn append_alr_occurrence(
    journal: &EventJournal,
    occurrence: AlrEventualityOccurrence,
) -> Result<usize, String> {
    journal.append(&occurrence.into_event_record()?)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn occurrence(state: LifecycleState) -> AlrEventualityOccurrence {
        AlrEventualityOccurrence {
            record_id: "alr-record-1".into(),
            local_event_id: "ALR-EVT-001".into(),
            event_type: "MALFORMED_JSON".into(),
            occurred_at: "2026-12-29T00:00:00Z".into(),
            source_component: "imia-alr-rust-verifier".into(),
            input_digest: Some("a".repeat(64)),
            artifact_digests: vec![],
            previous_state: if state == LifecycleState::Created {
                None
            } else {
                Some(LifecycleState::OutcomeCaptured)
            },
            proposed_state: state,
            evidence_refs: vec!["artifact:sha256:fixture".into()],
            verification_status: VerificationStatus::Pending,
            severity: Severity::Critical,
            recovery_action: "REJECT_INPUT_AND_RETAIN_DIAGNOSTIC".into(),
            governance_decision: GovernanceDecision::Pending,
            commit_sha: Some("b".repeat(40)),
            curriculum_reference: Some("PR-1116".into()),
            supersedes: None,
        }
    }

    #[test]
    fn local_alr_id_is_preserved_without_fabricating_canonical_mapping() {
        let record = occurrence(LifecycleState::Created).into_event_record().unwrap();
        assert_eq!(record.event_id, "UNCLASSIFIED");
        assert!(record.event_type.contains("ALR-EVT-001"));
        assert!(record.evidence_refs.iter().any(
            |r| r == "alr-local-event-id-utf8-hex:414c522d4556542d303031"
        ));
    }

    #[test]
    fn unclassified_alr_occurrence_cannot_be_promoted() {
        let mut item = occurrence(LifecycleState::IndependentlyVerified);
        item.verification_status = VerificationStatus::Verified;
        item.previous_state = Some(LifecycleState::OutcomeCaptured);
        assert!(item.into_event_record().is_err());
    }

    #[test]
    fn preserves_recovery_supersession_reference() {
        let mut item = occurrence(LifecycleState::Created);
        item.supersedes = Some("prior-alr-record".into());
        let record = item.into_event_record().unwrap();
        assert_eq!(record.supersedes.as_deref(), Some("prior-alr-record"));
    }

    #[test]
    fn appends_through_existing_event_journal_and_reopens() {
        let path = std::env::temp_dir().join(format!(
            "imia-alr-event-journal-{}.log",
            std::process::id()
        ));
        let _ = std::fs::remove_file(&path);
        let journal = EventJournal::new(&path);
        assert_eq!(append_alr_occurrence(&journal, occurrence(LifecycleState::Created)).unwrap(), 0);
        let records = EventJournal::new(&path).read_all().unwrap();
        assert_eq!(records.len(), 1);
        assert_eq!(records[0].event_id, "UNCLASSIFIED");
        assert!(records[0].event_type.contains("ALR-EVT-001"));
        let _ = std::fs::remove_file(path);
    }
}
