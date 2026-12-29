//! Rust-native bridge from the E001-E020 classifier to the existing assurance
//! EventJournal. One journal is created per (event ID, input digest), since each
//! journal models one event lifecycle. Evidence resolution and TECT-X
//! authorization remain separate.

use std::{
    fs,
    path::{Path, PathBuf},
};

use imia_assurance::eventuality::{
    EventJournal, EventRecord, GovernanceDecision, LifecycleState, Severity,
    VerificationStatus,
};
use sha2::{Digest, Sha256};

#[cfg(test)]
use std::sync::atomic::{AtomicU64, Ordering};

use crate::eventuality::{
    assess_dimacs_input, EventOccurrence, InputAssessment, InputIntegrityExpectations,
};

#[cfg(test)]
static TEMP_COUNTER: AtomicU64 = AtomicU64::new(0);

fn digest(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect()
}

fn valid_event_id(value: &str) -> bool {
    value
        .strip_prefix('E')
        .and_then(|number| number.parse::<u8>().ok())
        .map(|number| (1..=20).contains(&number) && value == format!("E{number:03}"))
        .unwrap_or(false)
}

fn evidence_digest(event: &EventOccurrence) -> String {
    let mut bytes = Vec::new();
    for item in &event.evidence {
        bytes.extend_from_slice(&(item.len() as u64).to_be_bytes());
        bytes.extend_from_slice(item.as_bytes());
    }
    digest(&bytes)
}

struct RecordContext<'a> {
    input_digest: &'a str,
    evidence_digest: &'a str,
    occurred_at: &'a str,
    commit_sha: Option<&'a str>,
}

fn make_record(
    event: &EventOccurrence,
    context: &RecordContext<'_>,
    record_id: String,
    previous_state: Option<LifecycleState>,
    proposed_state: LifecycleState,
    event_type: &str,
) -> EventRecord {
    EventRecord {
        record_id,
        event_id: event.event_id.to_owned(),
        event_type: event_type.to_owned(),
        experiment_id: None,
        claim_id: None,
        occurred_at: context.occurred_at.to_owned(),
        source_component: "imia-cnf".to_owned(),
        input_digest: Some(context.input_digest.to_owned()),
        artifact_digests: vec![context.evidence_digest.to_owned()],
        previous_state,
        proposed_state,
        evidence_refs: vec![format!(
            "cnf-candidate-evidence-sha256:{}",
            context.evidence_digest
        )],
        verification_status: VerificationStatus::Pending,
        severity: Severity::Medium,
        recovery_action:
            "NO_AUTOMATIC_RECOVERY; candidate-only; evidence resolution and TECT-X review pending"
                .to_owned(),
        governance_decision: GovernanceDecision::Pending,
        commit_sha: context.commit_sha.map(str::to_owned),
        curriculum_reference: Some("Module-13/E001-E020".to_owned()),
        supersedes: None,
    }
}

/// Recompute classification from exact source bytes before writing any journal.
///
/// Full evidence text remains in ResearchEventStore; journal evidence references
/// are content digests and do not by themselves establish evidence resolution.
pub fn persist_assessment(
    root: impl AsRef<Path>,
    raw: &[u8],
    expectations: &InputIntegrityExpectations,
    assessment: &InputAssessment,
    occurred_at: &str,
    commit_sha: Option<&str>,
) -> Result<Vec<PathBuf>, String> {
    if occurred_at.trim().is_empty() {
        return Err("occurred_at is required".into());
    }
    if commit_sha
        .is_some_and(|sha| sha.len() != 40 || !sha.bytes().all(|byte| byte.is_ascii_hexdigit()))
    {
        return Err("commit_sha must be a full 40-character hexadecimal SHA".into());
    }

    let recomputed = assess_dimacs_input(raw, expectations);
    if &recomputed != assessment || assessment.input_sha256 != digest(raw) {
        return Err(
            "assessment does not match fresh Rust classification of supplied source bytes".into(),
        );
    }
    if assessment.events.is_empty() || assessment.events.len() > 20 {
        return Err("assessment must contain between one and twenty candidates".into());
    }

    let mut seen = std::collections::BTreeSet::new();
    let mut total_evidence_bytes = 0usize;
    for event in &assessment.events {
        if !valid_event_id(event.event_id) || !seen.insert(event.event_id) {
            return Err(format!(
                "invalid or duplicate E001-E020 candidate: {}",
                event.event_id
            ));
        }
        let evidence_size = match event
            .evidence
            .iter()
            .try_fold(0usize, |total, item| total.checked_add(item.len()))
        {
            Some(size) if size <= 65_536 => size,
            _ => {
                return Err(format!(
                    "candidate {} has oversized evidence",
                    event.event_id
                ));
            }
        };
        if event.evidence.is_empty()
            || event.evidence.len() > 64
            || event
                .evidence
                .iter()
                .any(|item| item.trim().is_empty() || item.len() > 4096)
        {
            return Err(format!(
                "candidate {} has empty or oversized evidence",
                event.event_id
            ));
        }
        total_evidence_bytes = total_evidence_bytes
            .checked_add(evidence_size)
            .ok_or_else(|| "assessment evidence size overflow".to_owned())?;
        if total_evidence_bytes > 65_536 {
            return Err("assessment evidence exceeds the 64 KiB aggregate limit".into());
        }
    }

    let root = root.as_ref();
    fs::create_dir_all(root).map_err(|error| format!("create journal root: {error}"))?;
    let terminal_state = if assessment.formula.is_some() {
        LifecycleState::InputValidated
    } else {
        LifecycleState::Invalid
    };
    let mut paths = Vec::with_capacity(assessment.events.len());

    for event in &assessment.events {
        let candidate_evidence_digest = evidence_digest(event);
        let stem = format!(
            "{}-{}-{}",
            event.event_id, assessment.input_sha256, candidate_evidence_digest
        );
        let path = root.join(format!("{stem}.journal"));
        let journal = EventJournal::new(&path);

        let context = RecordContext {
            input_digest: &assessment.input_sha256,
            evidence_digest: &candidate_evidence_digest,
            occurred_at,
            commit_sha,
        };
        let created = make_record(
            event,
            &context,
            format!("cnf-{stem}-created"),
            None,
            LifecycleState::Created,
            "CNF_CANDIDATE_OBSERVED",
        );
        let classified = make_record(
            event,
            &context,
            format!("cnf-{stem}-classified"),
            Some(LifecycleState::Created),
            terminal_state,
            "CNF_CANDIDATE_CLASSIFIED",
        );

        match journal.read_all()?.as_slice() {
            [] => {
                journal.append(&created)?;
            }
            [prior_created, prior_classified]
                if prior_created == &created && prior_classified == &classified =>
            {
                paths.push(path);
                continue;
            }
            [prior_created] if prior_created == &created => {}
            _ => {
                return Err(format!(
                    "journal {} has conflicting or malformed history",
                    path.display()
                ));
            }
        }

        if journal.read_all()?.len() == 1 {
            journal.append(&classified)?;
        }
        if journal.read_all()?.as_slice() != [created, classified] {
            return Err(format!(
                "journal {} failed lifecycle read-back",
                path.display()
            ));
        }
        paths.push(path);
    }

    Ok(paths)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::Ordering;

    use crate::eventuality::{assess_dimacs_input, InputIntegrityExpectations};

    fn journal_root(label: &str) -> PathBuf {
        let sequence = TEMP_COUNTER.fetch_add(1, Ordering::Relaxed);
        std::env::temp_dir().join(format!(
            "imia-journal-{label}-{}-{sequence}",
            std::process::id()
        ))
    }

    #[test]
    fn valid_assessment_persists_two_candidate_only_lifecycle_records() {
        let raw = b"p cnf 2 1\n1 -2 0\n";
        let expectations = InputIntegrityExpectations::default();
        let assessment = assess_dimacs_input(raw, &expectations);
        let root = journal_root("valid");

        let paths = persist_assessment(
            &root,
            raw,
            &expectations,
            &assessment,
            "2026-12-28T00:00:00Z",
            None,
        )
        .unwrap();

        assert_eq!(paths.len(), assessment.events.len());
        for path in paths {
            let records = EventJournal::new(path).read_all().unwrap();
            assert_eq!(records.len(), 2);
            assert_eq!(records[0].proposed_state, LifecycleState::Created);
            assert_eq!(records[1].proposed_state, LifecycleState::InputValidated);
            assert_eq!(records[1].verification_status, VerificationStatus::Pending);
            assert_eq!(records[1].governance_decision, GovernanceDecision::Pending);
        }
        let _ = fs::remove_dir_all(root);
    }

    #[test]
    fn rejected_input_is_never_marked_input_validated() {
        let raw = b"p cnf x 1\n1 0\n";
        let expectations = InputIntegrityExpectations::default();
        let assessment = assess_dimacs_input(raw, &expectations);
        let root = journal_root("invalid");

        let paths = persist_assessment(
            &root,
            raw,
            &expectations,
            &assessment,
            "2026-12-28T00:00:00Z",
            None,
        )
        .unwrap();

        for path in paths {
            let records = EventJournal::new(path).read_all().unwrap();
            assert_eq!(
                records.last().unwrap().proposed_state,
                LifecycleState::Invalid
            );
        }
        let _ = fs::remove_dir_all(root);
    }

    #[test]
    fn forged_assessment_and_bad_commit_fail_before_filesystem_writes() {
        let raw = b"p cnf 1 1\n1 0\n";
        let expectations = InputIntegrityExpectations::default();
        let mut assessment = assess_dimacs_input(raw, &expectations);
        assessment.events.clear();
        let root = journal_root("forged");

        assert!(persist_assessment(
            &root,
            raw,
            &expectations,
            &assessment,
            "2026-12-28T00:00:00Z",
            None,
        )
        .is_err());
        assert!(!root.exists());

        let assessment = assess_dimacs_input(raw, &expectations);
        assert!(persist_assessment(
            &root,
            raw,
            &expectations,
            &assessment,
            "2026-12-28T00:00:00Z",
            Some("bad"),
        )
        .is_err());
        assert!(!root.exists());
    }

    #[test]
    fn retry_is_idempotent_and_corrupt_journal_fails_closed() {
        let raw = b"p cnf 1 1\n1 0\n";
        let expectations = InputIntegrityExpectations::default();
        let assessment = assess_dimacs_input(raw, &expectations);
        let root = journal_root("retry");

        let first = persist_assessment(
            &root,
            raw,
            &expectations,
            &assessment,
            "2026-12-28T00:00:00Z",
            None,
        )
        .unwrap();
        let second = persist_assessment(
            &root,
            raw,
            &expectations,
            &assessment,
            "2026-12-28T00:00:00Z",
            None,
        )
        .unwrap();
        assert_eq!(first, second);

        fs::write(&first[0], b"truncated").unwrap();
        assert!(persist_assessment(
            &root,
            raw,
            &expectations,
            &assessment,
            "2026-12-28T00:00:00Z",
            None,
        )
        .is_err());
        let _ = fs::remove_dir_all(root);
    }
}
