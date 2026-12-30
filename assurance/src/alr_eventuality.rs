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


/// Minimal structured rejection envelope emitted by the ALR verifier boundary.
/// The caller supplies digests of the exact input bytes and diagnostic bytes;
/// raw evidence and secrets are never copied into the event journal.
#[derive(Clone, Debug)]
pub struct AlrVerifierRejection {
    pub occurrence_id: String,
    pub local_event_id: String,
    pub rejection_code: String,
    pub occurred_at: String,
    pub input_digest: String,
    pub diagnostic_digest: String,
    pub source_component: String,
    pub commit_sha: Option<String>,
}

/// Persist a rejected verifier input through the existing EventJournal.
///
/// A two-record lifecycle (CREATED -> INVALID) is used because the journal
/// requires every run to begin at CREATED and enforces legal transitions.
/// The canonical event ID remains UNCLASSIFIED; ALR-local taxonomy labels are
/// retained as metadata until a reviewed E001-E160 mapping exists.
pub fn append_alr_verifier_rejection(
    journal: &EventJournal,
    rejection: AlrVerifierRejection,
) -> Result<(usize, usize), String> {
    let valid_digest = |value: &str| {
        value.len() == 64
            && value.bytes().all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
    };
    if rejection.occurrence_id.trim().is_empty() {
        return Err("ALR rejection occurrence_id is required".into());
    }
    if rejection.rejection_code.is_empty()
        || !rejection.rejection_code.bytes().all(|byte| {
            byte.is_ascii_uppercase() || byte.is_ascii_digit() || byte == b'_'
        })
    {
        return Err("ALR rejection_code must be uppercase ASCII identifier text".into());
    }
    if !valid_digest(&rejection.input_digest) || !valid_digest(&rejection.diagnostic_digest) {
        return Err("ALR rejection input and diagnostic digests must be lowercase SHA-256".into());
    }
    if let Some(commit) = &rejection.commit_sha {
        if commit.len() != 40
            || !commit.bytes().all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
        {
            return Err("ALR rejection commit_sha must be lowercase 40-character Git SHA".into());
        }
    }
    let known_local_id = rejection.local_event_id.strip_prefix("ALR-EVT-")
        .and_then(|suffix| suffix.parse::<u8>().ok())
        .is_some_and(|number| (1..=15).contains(&number));
    let local_id = if known_local_id {
        rejection.local_event_id.clone()
    } else {
        "ALR-EVT-015".to_owned()
    };
    let common_refs = vec![
        format!("input:sha256:{}", rejection.input_digest),
        format!("diagnostic:sha256:{}", rejection.diagnostic_digest),
    ];
    let created = AlrEventualityOccurrence {
        record_id: format!("{}:received", rejection.occurrence_id),
        local_event_id: local_id.clone(),
        event_type: if known_local_id {
            format!("{}_RECEIVED", rejection.rejection_code)
        } else {
            format!("UNKNOWN_EVENT:{}:RECEIVED", rejection.local_event_id)
        },
        occurred_at: rejection.occurred_at.clone(),
        source_component: rejection.source_component.clone(),
        input_digest: Some(rejection.input_digest.clone()),
        artifact_digests: vec![rejection.diagnostic_digest.clone()],
        previous_state: None,
        proposed_state: LifecycleState::Created,
        evidence_refs: common_refs.clone(),
        verification_status: VerificationStatus::Pending,
        severity: Severity::High,
        recovery_action: "PRESERVE_INPUT_AND_DIAGNOSTIC;DO_NOT_PROMOTE".into(),
        governance_decision: GovernanceDecision::Pending,
        commit_sha: rejection.commit_sha.clone(),
        curriculum_reference: None,
        supersedes: None,
    };
    let rejected = AlrEventualityOccurrence {
        record_id: format!("{}:rejected", rejection.occurrence_id),
        local_event_id: local_id,
        event_type: if known_local_id {
            format!("{}_REJECTED", rejection.rejection_code)
        } else {
            format!("UNKNOWN_EVENT:{}:REJECTED", rejection.local_event_id)
        },
        occurred_at: rejection.occurred_at.clone(),
        source_component: rejection.source_component.clone(),
        input_digest: Some(rejection.input_digest.clone()),
        artifact_digests: vec![rejection.diagnostic_digest.clone()],
        previous_state: Some(LifecycleState::Created),
        proposed_state: LifecycleState::Invalid,
        evidence_refs: common_refs,
        verification_status: VerificationStatus::Failed,
        severity: Severity::High,
        recovery_action: "PRESERVE_ORIGINAL;INVESTIGATE;RETRY_AS_NEW_OCCURRENCE".into(),
        governance_decision: GovernanceDecision::Pending,
        commit_sha: rejection.commit_sha.clone(),
        curriculum_reference: None,
        supersedes: None,
    };
    let records = vec![
        created.into_event_record()?,
        rejected.into_event_record()?,
    ];
    let first = journal.append_batch(&records)?;
    let second = first + 1;
    Ok((first, second))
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

    fn rejection(id: &str, local_event_id: &str) -> AlrVerifierRejection {
        AlrVerifierRejection {
            occurrence_id: id.into(),
            local_event_id: local_event_id.into(),
            rejection_code: "DIGEST_MISMATCH".into(),
            occurred_at: "2026-12-29T00:00:00Z".into(),
            input_digest: "a".repeat(64),
            diagnostic_digest: "b".repeat(64),
            source_component: "imia-alr-rust-verifier".into(),
            commit_sha: Some("c".repeat(40)),
        }
    }

    #[test]
    fn structured_rejection_is_durably_persisted_as_created_then_invalid() {
        let path = std::env::temp_dir().join(format!(
            "imia-alr-rejection-{}-{}.log", std::process::id(),
            std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos()
        ));
        let journal = EventJournal::new(&path);
        assert_eq!(append_alr_verifier_rejection(
            &journal, rejection("reject-1", "ALR-EVT-003")
        ).unwrap(), (0, 1));
        let records = EventJournal::new(&path).read_all().unwrap();
        assert_eq!(records.len(), 2);
        assert_eq!(records[0].proposed_state, LifecycleState::Created);
        assert_eq!(records[1].previous_state, Some(LifecycleState::Created));
        assert_eq!(records[1].proposed_state, LifecycleState::Invalid);
        assert_eq!(records[1].verification_status, VerificationStatus::Failed);
        assert_eq!(records[1].event_id, "UNCLASSIFIED");
        assert!(records[1].event_type.contains("ALR-EVT-003"));
        assert!(records[1].evidence_refs.iter().any(|r| r == &format!("input:sha256:{}", "a".repeat(64))));
        let _ = std::fs::remove_file(path);
    }

    #[test]
    fn unknown_local_event_is_retained_as_unclassified_and_never_promoted() {
        let path = std::env::temp_dir().join(format!(
            "imia-alr-unknown-{}-{}.log", std::process::id(),
            std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos()
        ));
        let journal = EventJournal::new(&path);
        append_alr_verifier_rejection(&journal, rejection("unknown-1", "ALR-EVT-999")).unwrap();
        let records = EventJournal::new(&path).read_all().unwrap();
        assert_eq!(records[1].event_id, "UNCLASSIFIED");
        assert!(records[1].event_type.contains("UNKNOWN_EVENT:ALR-EVT-999"));
        assert_eq!(records[1].proposed_state, LifecycleState::Invalid);
        assert_ne!(records[1].proposed_state, LifecycleState::IndependentlyVerified);
        let _ = std::fs::remove_file(path);
    }

    #[test]
    fn malformed_rejection_digest_is_rejected_before_journal_write() {
        let path = std::env::temp_dir().join(format!(
            "imia-alr-invalid-rejection-{}-{}.log", std::process::id(),
            std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos()
        ));
        let journal = EventJournal::new(&path);
        let mut item = rejection("reject-bad", "ALR-EVT-003");
        item.input_digest = "not-a-digest".into();
        assert!(append_alr_verifier_rejection(&journal, item).is_err());
        assert!(EventJournal::new(&path).read_all().unwrap().is_empty());
        let _ = std::fs::remove_file(path);
    }


    #[test]
    fn invalid_batch_is_rejected_before_any_journal_write() {
        let path = std::env::temp_dir().join(format!(
            "imia-alr-batch-invalid-{}-{}.log", std::process::id(),
            std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos()
        ));
        let journal = EventJournal::new(&path);
        let first = occurrence(LifecycleState::Created).into_event_record().unwrap();
        let duplicate = first.clone();
        assert!(journal.append_batch(&[first, duplicate]).is_err());
        assert!(EventJournal::new(&path).read_all().unwrap().is_empty());
        let _ = std::fs::remove_file(path);
    }

    #[test]
    fn rejection_batch_is_contiguous_and_preserves_lifecycle_order() {
        let path = std::env::temp_dir().join(format!(
            "imia-alr-batch-valid-{}-{}.log", std::process::id(),
            std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos()
        ));
        let journal = EventJournal::new(&path);
        assert_eq!(append_alr_verifier_rejection(
            &journal, rejection("batch-1", "ALR-EVT-003")
        ).unwrap(), (0, 1));
        let records = EventJournal::new(&path).read_all().unwrap();
        assert_eq!(records.len(), 2);
        assert_eq!(records[0].proposed_state, LifecycleState::Created);
        assert_eq!(records[1].previous_state, Some(LifecycleState::Created));
        assert_eq!(records[1].proposed_state, LifecycleState::Invalid);
        let _ = std::fs::remove_file(path);
    }

}
