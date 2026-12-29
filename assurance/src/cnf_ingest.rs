//! Rust-native bridge from the E001-E020 classifier to the existing assurance EventJournal.
//! One journal is created per (event ID, input digest), since each journal models
//! one event lifecycle. Evidence resolution and TECT-X authorization remain separate.
use std::{fs, path::{Path, PathBuf}, sync::atomic::{AtomicU64, Ordering}};
use imia_cnf::eventuality::{assess_dimacs_input, EventOccurrence, InputAssessment, InputIntegrityExpectations};
use sha2::{Digest, Sha256};
use crate::eventuality::{EventJournal, EventRecord, GovernanceDecision, LifecycleState, Severity, VerificationStatus};

static TEMP_COUNTER: AtomicU64 = AtomicU64::new(0);
fn digest(bytes: &[u8]) -> String {
    Sha256::digest(bytes).iter().map(|b| format!("{b:02x}")).collect()
}
fn valid_event_id(value: &str) -> bool {
    value.strip_prefix('E').and_then(|n| n.parse::<u8>().ok())
        .map(|n| (1..=20).contains(&n) && value == format!("E{n:03}")).unwrap_or(false)
}
fn evidence_digest(event: &EventOccurrence) -> String {
    let mut bytes = Vec::new();
    for item in &event.evidence {
        bytes.extend_from_slice(&(item.len() as u64).to_be_bytes());
        bytes.extend_from_slice(item.as_bytes());
    }
    digest(&bytes)
}
fn make_record(event: &EventOccurrence, input: &str, evidence: &str, at: &str,
    commit: Option<&str>, id: String, from: Option<LifecycleState>,
    to: LifecycleState, kind: &str) -> EventRecord {
    EventRecord {
        record_id: id, event_id: event.event_id.to_owned(), event_type: kind.to_owned(),
        experiment_id: None, claim_id: None, occurred_at: at.to_owned(),
        source_component: "imia-cnf".to_owned(), input_digest: Some(input.to_owned()),
        artifact_digests: vec![evidence.to_owned()], previous_state: from, proposed_state: to,
        evidence_refs: vec![format!("cnf-candidate-evidence-sha256:{evidence}")],
        verification_status: VerificationStatus::Pending, severity: Severity::Medium,
        recovery_action: "NO_AUTOMATIC_RECOVERY; candidate-only; evidence resolution and TECT-X review pending".to_owned(),
        governance_decision: GovernanceDecision::Pending, commit_sha: commit.map(str::to_owned),
        curriculum_reference: Some("Module-13/E001-E020".to_owned()), supersedes: None,
    }
}

/// Recompute classification from the exact source bytes before writing any journal.
/// Full evidence text remains in ResearchEventStore; journal evidence refs are digests.
pub fn persist_assessment(root: impl AsRef<Path>, raw: &[u8],
    expectations: &InputIntegrityExpectations, assessment: &InputAssessment,
    occurred_at: &str, commit_sha: Option<&str>) -> Result<Vec<PathBuf>, String> {
    if occurred_at.trim().is_empty() { return Err("occurred_at is required".into()); }
    if commit_sha.is_some_and(|s| s.len() != 40 || !s.bytes().all(|b| b.is_ascii_hexdigit())) {
        return Err("commit_sha must be a full 40-character hexadecimal SHA".into());
    }
    let recomputed = assess_dimacs_input(raw, expectations);
    if &recomputed != assessment || assessment.input_sha256 != digest(raw) {
        return Err("assessment does not match fresh Rust classification of supplied source bytes".into());
    }
    if assessment.events.is_empty() || assessment.events.len() > 20 {
        return Err("assessment must contain between one and twenty candidates".into());
    }
    let mut seen = std::collections::BTreeSet::new();
    for event in &assessment.events {
        if !valid_event_id(event.event_id) || !seen.insert(event.event_id) {
            return Err(format!("invalid or duplicate E001-E020 candidate: {}", event.event_id));
        }
        let size: usize = event.evidence.iter().map(String::len).sum();
        if event.evidence.is_empty() || event.evidence.len() > 64 || size > 65_536
            || event.evidence.iter().any(|s| s.trim().is_empty() || s.len() > 4096) {
            return Err(format!("candidate {} has empty or oversized evidence", event.event_id));
        }
    }
    let root = root.as_ref();
    fs::create_dir_all(root).map_err(|e| format!("create journal root: {e}"))?;
    let terminal = if assessment.formula.is_some() { LifecycleState::InputValidated } else { LifecycleState::Invalid };
    let mut paths = Vec::with_capacity(assessment.events.len());
    for event in &assessment.events {
        let evidence = evidence_digest(event);
        let stem = format!("{}-{}", event.event_id, assessment.input_sha256);
        let path = root.join(format!("{stem}.journal"));
        let journal = EventJournal::new(&path);
        let created = make_record(event, &assessment.input_sha256, &evidence, occurred_at,
            commit_sha, format!("cnf-{stem}-created"), None, LifecycleState::Created,
            "CNF_CANDIDATE_OBSERVED");
        let classified = make_record(event, &assessment.input_sha256, &evidence, occurred_at,
            commit_sha, format!("cnf-{stem}-classified"), Some(LifecycleState::Created),
            terminal, "CNF_CANDIDATE_CLASSIFIED");
        match journal.read_all()?.as_slice() {
            [] => { journal.append(&created)?; }
            [a, b] if a == &created && b == &classified => { paths.push(path); continue; }
            [a] if a == &created => {}
            _ => return Err(format!("journal {} has conflicting or malformed history", path.display())),
        }
        if journal.read_all()?.len() == 1 { journal.append(&classified)?; }
        if journal.read_all()?.as_slice() != [created, classified] {
            return Err(format!("journal {} failed lifecycle read-back", path.display()));
        }
        paths.push(path);
    }
    Ok(paths)
}

#[cfg(test)]
mod tests {
    use super::*;
    use imia_cnf::eventuality::{assess_dimacs_input, InputIntegrityExpectations};
    fn root(label: &str) -> PathBuf {
        let n = TEMP_COUNTER.fetch_add(1, Ordering::Relaxed);
        std::env::temp_dir().join(format!("imia-journal-{label}-{}-{n}", std::process::id()))
    }
    #[test]
    fn valid_assessment_persists_two_candidate_only_lifecycle_records() {
        let raw = b"p cnf 2 1\n1 -2 0\n";
        let exp = InputIntegrityExpectations::default();
        let assessment = assess_dimacs_input(raw, &exp);
        let dir = root("valid");
        let paths = persist_assessment(&dir, raw, &exp, &assessment, "2026-12-28T00:00:00Z", None).unwrap();
        assert_eq!(paths.len(), assessment.events.len());
        for path in paths {
            let records = EventJournal::new(path).read_all().unwrap();
            assert_eq!(records.len(), 2);
            assert_eq!(records[0].proposed_state, LifecycleState::Created);
            assert_eq!(records[1].proposed_state, LifecycleState::InputValidated);
            assert_eq!(records[1].verification_status, VerificationStatus::Pending);
            assert_eq!(records[1].governance_decision, GovernanceDecision::Pending);
        }
        let _ = fs::remove_dir_all(dir);
    }
    #[test]
    fn rejected_input_is_never_marked_input_validated() {
        let raw = b"p cnf x 1\n1 0\n";
        let exp = InputIntegrityExpectations::default();
        let assessment = assess_dimacs_input(raw, &exp);
        let dir = root("invalid");
        for path in persist_assessment(&dir, raw, &exp, &assessment, "2026-12-28T00:00:00Z", None).unwrap() {
            assert_eq!(EventJournal::new(path).read_all().unwrap().last().unwrap().proposed_state, LifecycleState::Invalid);
        }
        let _ = fs::remove_dir_all(dir);
    }
    #[test]
    fn forged_assessment_and_bad_commit_fail_before_filesystem_writes() {
        let raw = b"p cnf 1 1\n1 0\n";
        let exp = InputIntegrityExpectations::default();
        let mut assessment = assess_dimacs_input(raw, &exp);
        assessment.events.clear();
        let dir = root("forged");
        assert!(persist_assessment(&dir, raw, &exp, &assessment, "2026-12-28T00:00:00Z", None).is_err());
        assert!(!dir.exists());
        let assessment = assess_dimacs_input(raw, &exp);
        assert!(persist_assessment(&dir, raw, &exp, &assessment, "2026-12-28T00:00:00Z", Some("bad")).is_err());
        assert!(!dir.exists());
    }
    #[test]
    fn retry_is_idempotent_and_corrupt_journal_fails_closed() {
        let raw = b"p cnf 1 1\n1 0\n";
        let exp = InputIntegrityExpectations::default();
        let assessment = assess_dimacs_input(raw, &exp);
        let dir = root("retry");
        let first = persist_assessment(&dir, raw, &exp, &assessment, "2026-12-28T00:00:00Z", None).unwrap();
        let second = persist_assessment(&dir, raw, &exp, &assessment, "2026-12-28T00:00:00Z", None).unwrap();
        assert_eq!(first, second);
        fs::write(&first[0], b"truncated").unwrap();
        assert!(persist_assessment(&dir, raw, &exp, &assessment, "2026-12-28T00:00:00Z", None).is_err());
        let _ = fs::remove_dir_all(dir);
    }
}
