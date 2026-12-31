//! E066-E080 evidence-bound formal and cross-language integration events.
//!
//! Outcomes are caller-captured observations. Missing fields mean NOT_RUN /
//! unknown, never failure. A candidate is not an accepted assurance claim.
use sha2::{Digest, Sha256};
use std::collections::BTreeSet;

pub const SOURCE_COMPONENT: &str = "rust/imia-cnf/src/formal_integration_eventuality.rs";

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct FormalIntegrationObservation {
    pub occurrence_id: String,
    pub source_commit: String,
    /// Exact shared fixture bytes, when a fixture was part of the observation.
    pub shared_fixture: Option<Vec<u8>>,
    /// Exact dependency-lock bytes, when dependency provenance was captured.
    pub dependency_lock: Option<Vec<u8>>,
    pub evidence_refs: Vec<String>,

    /// Some(true) = observed success; Some(false) = observed failure; None = not run.
    pub rust_build_succeeded: Option<bool>,
    pub rust_format_succeeded: Option<bool>,
    pub rust_tests_succeeded: Option<bool>,
    pub clippy_succeeded: Option<bool>,
    pub cpp_compile_succeeded: Option<bool>,
    pub cpp_witness_checker_succeeded: Option<bool>,
    pub rust_cpp_results_agree: Option<bool>,
    pub lean_compile_succeeded: Option<bool>,
    pub lean_theorem_complete: Option<bool>,
    /// Whether a proof-to-executable-implementation correspondence was established.
    pub implementation_correspondence_established: Option<bool>,
    /// Whether independently captured fixture digests were equal.
    pub shared_fixture_digests_match: Option<bool>,
    /// Whether the required dependency versions were shown to match.
    pub dependency_versions_match: Option<bool>,
    pub cross_language_bridge_succeeded: Option<bool>,
    /// Whether independently assessed formal and executable semantics agree.
    pub formal_executable_semantics_agree: Option<bool>,
    pub independent_implementation_identity: Option<String>,
    /// Some(true) only when an independent implementation actually reproduced
    /// the recorded result; this is not a general proof of correctness.
    pub independent_reproduction_succeeded: Option<bool>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct FormalIntegrationEventCandidate {
    pub event_id: &'static str,
    pub occurrence_id: String,
    pub source_commit: String,
    pub source_component: &'static str,
    pub reason: &'static str,
    pub shared_fixture_sha256: Option<String>,
    pub dependency_lock_sha256: Option<String>,
    pub evidence_refs: Vec<String>,
    pub verification_status: &'static str,
    pub governance_decision: &'static str,
}

fn valid_hex(value: &str, length: usize) -> bool {
    value.len() == length && value.bytes().all(|b| b.is_ascii_hexdigit())
}

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn validate(o: &FormalIntegrationObservation) -> Result<(), String> {
    if o.occurrence_id.trim().is_empty() {
        return Err("occurrence_id is required".into());
    }
    if !valid_hex(&o.source_commit, 40) {
        return Err("source_commit must be a full hexadecimal commit SHA".into());
    }
    if o.evidence_refs.is_empty() {
        return Err("content-addressed evidence references are required".into());
    }
    let mut unique = BTreeSet::new();
    for reference in &o.evidence_refs {
        let hash = reference
            .strip_prefix("artifact:sha256:")
            .or_else(|| reference.strip_prefix("sha256:"))
            .ok_or_else(|| "evidence references must be SHA-256 content addresses".to_owned())?;
        if !valid_hex(hash, 64) || hash.bytes().any(|b| b.is_ascii_uppercase()) {
            return Err("evidence references must use lowercase SHA-256 digests".into());
        }
        if !unique.insert(reference) {
            return Err("duplicate evidence reference".into());
        }
    }
    Ok(())
}

/// Classify only explicitly observed outcomes. None is preserved as absence of
/// evidence and does not create a failure event.
pub fn classify_formal_integration_eventualities(
    o: &FormalIntegrationObservation,
) -> Result<Vec<FormalIntegrationEventCandidate>, String> {
    validate(o)?;
    let fixture_hash = o.shared_fixture.as_deref().map(digest);
    let dependency_hash = o.dependency_lock.as_deref().map(digest);
    let mut events = Vec::new();
    let mut emit = |event_id: &'static str, reason: &'static str| {
        events.push(FormalIntegrationEventCandidate {
            event_id,
            occurrence_id: format!("{}:{event_id}", o.occurrence_id),
            source_commit: o.source_commit.clone(),
            source_component: SOURCE_COMPONENT,
            reason,
            shared_fixture_sha256: fixture_hash.clone(),
            dependency_lock_sha256: dependency_hash.clone(),
            evidence_refs: o.evidence_refs.clone(),
            verification_status: "UNVERIFIED",
            governance_decision: "PENDING",
        });
    };

    if o.rust_build_succeeded == Some(true) {
        emit("E066", "Rust build success was explicitly observed.");
    }
    if o.rust_format_succeeded == Some(false) {
        emit(
            "E067",
            "Rust formatting check failure was explicitly observed.",
        );
    }
    if o.rust_tests_succeeded == Some(false) {
        emit("E068", "Rust test failure was explicitly observed.");
    }
    if o.clippy_succeeded == Some(false) {
        emit("E069", "Clippy failure was explicitly observed.");
    }
    if o.cpp_compile_succeeded == Some(false) {
        emit("E070", "C++ compilation failure was explicitly observed.");
    }
    if o.cpp_witness_checker_succeeded == Some(false) {
        emit(
            "E071",
            "C++ witness-checker failure was explicitly observed.",
        );
    }
    if o.rust_cpp_results_agree == Some(false) {
        emit(
            "E072",
            "Rust and C++ checker results were explicitly observed to disagree.",
        );
    }
    if o.lean_compile_succeeded == Some(false) {
        emit("E073", "Lean compilation failure was explicitly observed.");
    }
    if o.lean_theorem_complete == Some(false) {
        emit(
            "E074",
            "The Lean theorem was explicitly observed to be incomplete.",
        );
    }
    if o.implementation_correspondence_established == Some(false) {
        emit(
            "E075",
            "Proof-to-implementation correspondence was explicitly found missing.",
        );
    }
    if o.shared_fixture_digests_match == Some(false) {
        emit(
            "E076",
            "Cross-language shared-fixture digests were explicitly observed to differ.",
        );
    }
    if o.dependency_versions_match == Some(false) {
        emit(
            "E077",
            "Required dependency versions were explicitly observed to differ.",
        );
    }
    if o.cross_language_bridge_succeeded == Some(false) {
        emit(
            "E078",
            "The cross-language bridge was explicitly observed to fail.",
        );
    }
    if o.formal_executable_semantics_agree == Some(false) {
        emit(
            "E079",
            "Formal and executable semantics were explicitly observed to disagree.",
        );
    }
    if o.independent_reproduction_succeeded == Some(true)
        && o.independent_implementation_identity
            .as_deref()
            .is_some_and(|s| !s.trim().is_empty())
    {
        emit(
            "E080",
            "A named independent implementation reproduced the recorded result.",
        );
    }

    Ok(events)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn observation() -> FormalIntegrationObservation {
        FormalIntegrationObservation {
            occurrence_id: "formal-run-1".into(),
            source_commit: "a".repeat(40),
            shared_fixture: Some(b"shared fixture v1\n".to_vec()),
            dependency_lock: Some(b"pinned-dependencies-v1\n".to_vec()),
            evidence_refs: vec![format!("artifact:sha256:{}", "b".repeat(64))],
            rust_build_succeeded: None,
            rust_format_succeeded: None,
            rust_tests_succeeded: None,
            clippy_succeeded: None,
            cpp_compile_succeeded: None,
            cpp_witness_checker_succeeded: None,
            rust_cpp_results_agree: None,
            lean_compile_succeeded: None,
            lean_theorem_complete: None,
            implementation_correspondence_established: None,
            shared_fixture_digests_match: None,
            dependency_versions_match: None,
            cross_language_bridge_succeeded: None,
            formal_executable_semantics_agree: None,
            independent_implementation_identity: None,
            independent_reproduction_succeeded: None,
        }
    }

    fn ids(o: &FormalIntegrationObservation) -> Vec<&'static str> {
        classify_formal_integration_eventualities(o)
            .unwrap()
            .into_iter()
            .map(|event| event.event_id)
            .collect()
    }

    #[test]
    fn absent_observations_do_not_become_failures() {
        assert!(ids(&observation()).is_empty());
    }

    #[test]
    fn maps_each_explicit_failure_to_its_event_id() {
        let mut o = observation();
        o.rust_format_succeeded = Some(false);
        o.rust_tests_succeeded = Some(false);
        o.clippy_succeeded = Some(false);
        o.cpp_compile_succeeded = Some(false);
        o.cpp_witness_checker_succeeded = Some(false);
        o.rust_cpp_results_agree = Some(false);
        o.lean_compile_succeeded = Some(false);
        o.lean_theorem_complete = Some(false);
        o.implementation_correspondence_established = Some(false);
        o.shared_fixture_digests_match = Some(false);
        o.dependency_versions_match = Some(false);
        o.cross_language_bridge_succeeded = Some(false);
        o.formal_executable_semantics_agree = Some(false);
        assert_eq!(
            ids(&o),
            vec![
                "E067", "E068", "E069", "E070", "E071", "E072", "E073", "E074", "E075", "E076",
                "E077", "E078", "E079"
            ]
        );
    }

    #[test]
    fn positive_events_require_observed_success_and_identity() {
        let mut o = observation();
        o.rust_build_succeeded = Some(true);
        o.independent_reproduction_succeeded = Some(true);
        assert_eq!(ids(&o), vec!["E066"]);
        o.independent_implementation_identity = Some("independent-checker@2.1".into());
        assert_eq!(ids(&o), vec!["E066", "E080"]);
    }

    #[test]
    fn candidates_remain_unverified_and_pending() {
        let mut o = observation();
        o.rust_build_succeeded = Some(true);
        let events = classify_formal_integration_eventualities(&o).unwrap();
        assert_eq!(events[0].verification_status, "UNVERIFIED");
        assert_eq!(events[0].governance_decision, "PENDING");
        assert_eq!(
            events[0].shared_fixture_sha256.as_deref(),
            Some(digest(b"shared fixture v1\n").as_str())
        );
    }

    #[test]
    fn rejects_unbound_or_duplicate_evidence() {
        let mut o = observation();
        o.evidence_refs.clear();
        assert!(classify_formal_integration_eventualities(&o).is_err());
        let mut o = observation();
        o.evidence_refs.push(o.evidence_refs[0].clone());
        assert!(classify_formal_integration_eventualities(&o).is_err());
    }
}
