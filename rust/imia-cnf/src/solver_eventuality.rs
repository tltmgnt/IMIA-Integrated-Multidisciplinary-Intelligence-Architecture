//! E021-E040 solver-execution eventuality detection and classification.
//!
//! This module consumes a caller-captured process observation. It does not
//! execute a solver, invent missing process facts, persist occurrences, or
//! promote solver-reported SAT/UNSAT results. Canonical event definitions remain
//! in EVENTUALITY_CATALOG.json; this module only emits canonical IDs.

use crate::e25_status::{
    classify_solver_run, ProcessTermination, ReportedSolverStatus, SolverRunDisposition,
};
use std::collections::BTreeSet;

pub const SOURCE_COMPONENT: &str = "rust/imia-cnf/src/solver_eventuality.rs";

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SolverExecutionObservation {
    pub occurrence_id: String,
    pub source_commit: String,
    pub solver_identity: String,
    pub input_sha256: String,
    pub evidence_refs: Vec<String>,
    pub spawned: bool,
    pub termination: ProcessTermination,
    pub process_crashed: bool,
    pub timed_out: bool,
    pub output_truncated: bool,
    pub stdout: Vec<u8>,
    pub stderr: Vec<u8>,
    pub memory_limit_exceeded: bool,
    pub unexpected_exit_code: bool,
    pub exit_status_contradiction: bool,
    pub timeout_flag_contradiction: bool,
    pub conflicting_outputs: bool,
    pub finished_after_deadline: bool,
    pub user_interrupted: bool,
    pub externally_terminated: bool,
    pub configuration_changed: bool,
    pub binary_revision_mismatch: bool,
    pub nondeterministic_behavior: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SolverEventCandidate {
    pub event_id: &'static str,
    pub occurrence_id: String,
    pub source_commit: String,
    pub source_component: &'static str,
    pub reason: &'static str,
    pub evidence_refs: Vec<String>,
    /// Candidate observations are never proof or claim-promotion decisions.
    pub verification_status: &'static str,
    pub governance_decision: &'static str,
}

fn valid_hex(value: &str, length: usize) -> bool {
    value.len() == length && value.bytes().all(|byte| byte.is_ascii_hexdigit())
}

fn validate_observation(observation: &SolverExecutionObservation) -> Result<(), String> {
    if observation.occurrence_id.trim().is_empty() {
        return Err("solver observation occurrence_id is required".into());
    }
    if !valid_hex(&observation.source_commit, 40) {
        return Err("source_commit must be a full 40-character hexadecimal SHA".into());
    }
    if observation.solver_identity.trim().is_empty() {
        return Err("solver_identity is required".into());
    }
    if !valid_hex(&observation.input_sha256, 64) {
        return Err("input_sha256 must be a 64-character hexadecimal digest".into());
    }
    if observation.evidence_refs.is_empty() {
        return Err("content-addressed process and input evidence references are required".into());
    }
    let mut unique = BTreeSet::new();
    for reference in &observation.evidence_refs {
        let digest = reference
            .strip_prefix("artifact:sha256:")
            .or_else(|| reference.strip_prefix("sha256:"));
        let Some(digest) = digest else {
            return Err(
                "evidence references must be lowercase content-addressed SHA-256 artifacts".into(),
            );
        };
        if !valid_hex(digest, 64) || digest.bytes().any(|byte| byte.is_ascii_uppercase()) {
            return Err(
                "evidence references must be lowercase content-addressed SHA-256 artifacts".into(),
            );
        }
        if !unique.insert(reference) {
            return Err("duplicate evidence reference".into());
        }
    }
    if !observation.spawned && observation.termination != ProcessTermination::Unknown {
        return Err("a solver that did not spawn cannot have a process termination status".into());
    }
    Ok(())
}

/// Classify supported E021-E040 observations without claiming complete lifecycle
/// coverage. Multiple IDs may be emitted when one process observation establishes
/// distinct simultaneous conditions (for example, a crash and an unexpected code).
pub fn classify_solver_eventualities(
    observation: &SolverExecutionObservation,
) -> Result<Vec<SolverEventCandidate>, String> {
    validate_observation(observation)?;

    let mut candidates = Vec::new();
    let mut emit = |event_id, reason| {
        candidates.push(SolverEventCandidate {
            event_id,
            occurrence_id: format!("{}:{event_id}", observation.occurrence_id),
            source_commit: observation.source_commit.clone(),
            source_component: SOURCE_COMPONENT,
            reason,
            evidence_refs: observation.evidence_refs.clone(),
            verification_status: "UNVERIFIED",
            governance_decision: "PENDING",
        });
    };

    if !observation.spawned {
        emit(
            "E022",
            "Solver process could not be started; preserve the spawn diagnostic.",
        );
        return Ok(candidates);
    }
    emit(
        "E021",
        "Solver process started; executable identity and arguments remain evidence-bound.",
    );

    let disposition = classify_solver_run(
        observation.termination,
        observation.timed_out,
        observation.output_truncated,
        &observation.stdout,
    );

    if observation.process_crashed {
        emit("E023", "Solver process crash was established by the process supervisor; retain diagnostics and raw output.");
    }

    match disposition {
        SolverRunDisposition::ReportedSat => {
            emit(
                "E024",
                "Solver reported SAT; witness verification remains a separate obligation.",
            );
        }
        SolverRunDisposition::ReportedUnsatUnverified => {
            emit(
                "E025",
                "Solver reported UNSAT; certificate verification remains a separate obligation.",
            );
        }
        SolverRunDisposition::ReportedUnknown => {
            emit(
                "E026",
                "Solver reported UNKNOWN; preserve the inconclusive outcome and artifacts.",
            );
        }
        SolverRunDisposition::TimedOut => {
            emit(
                "E027",
                "Solver execution exceeded its declared wall-time limit.",
            );
        }
        SolverRunDisposition::MalformedOutput(_) => {
            if !observation.stdout.is_empty() || !observation.stderr.is_empty() {
                emit(
                    "E033",
                    "Solver output could not be parsed under the strict status-record contract.",
                );
            }
        }
        _ => {}
    }

    if observation.stdout.is_empty() && observation.stderr.is_empty() {
        emit(
            "E032",
            "Solver produced no retained stdout or stderr bytes.",
        );
    }
    if observation.memory_limit_exceeded {
        emit(
            "E028",
            "Solver execution was terminated or constrained by the memory limit.",
        );
    }
    if observation.unexpected_exit_code {
        emit(
            "E029",
            "Exit code is unexpected under the declared solver adapter policy.",
        );
    }
    if observation.exit_status_contradiction {
        emit(
            "E030",
            "Exit code and reported solver outcome are contradictory.",
        );
    }
    if observation.timeout_flag_contradiction {
        emit(
            "E031",
            "Timeout flag and process timing/termination record are contradictory.",
        );
    }
    if observation.conflicting_outputs {
        emit(
            "E034",
            "Independent or repeated output records conflict; quarantine the result.",
        );
    }
    if observation.finished_after_deadline {
        emit(
            "E035",
            "Solver completion was observed after the declared deadline.",
        );
    }
    if observation.user_interrupted {
        emit("E036", "Solver execution was interrupted by the user.");
    }
    if observation.externally_terminated {
        emit(
            "E037",
            "Solver execution was terminated by an external actor or supervisor.",
        );
    }
    if observation.configuration_changed {
        emit(
            "E038",
            "Solver configuration differs; preserve it as a distinct experiment identity.",
        );
    }
    if observation.binary_revision_mismatch {
        emit(
            "E039",
            "Observed solver binary does not match its declared revision.",
        );
    }
    if observation.nondeterministic_behavior {
        emit(
            "E040",
            "Equivalent declared runs produced nondeterministic behavior; preserve all outcomes.",
        );
    }

    Ok(candidates)
}

/// Convert the strict status parser result to the canonical reported-status
/// family. This helper intentionally does not validate SAT witnesses or UNSAT proofs.
pub fn reported_status(stdout: &[u8]) -> Result<Option<ReportedSolverStatus>, String> {
    if stdout.is_empty() {
        return Ok(None);
    }
    crate::e25_status::parse_solver_status(stdout)
        .map(Some)
        .map_err(|error| error.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn observation() -> SolverExecutionObservation {
        SolverExecutionObservation {
            occurrence_id: "solver-run-1".into(),
            source_commit: "a".repeat(40),
            solver_identity: "solver-x@1.2.3".into(),
            input_sha256: "b".repeat(64),
            evidence_refs: vec!["artifact:sha256:".to_owned() + &"c".repeat(64)],
            spawned: true,
            termination: ProcessTermination::Exited { code: 0 },
            process_crashed: false,
            timed_out: false,
            output_truncated: false,
            stdout: b"s SATISFIABLE\n".to_vec(),
            stderr: Vec::new(),
            memory_limit_exceeded: false,
            unexpected_exit_code: false,
            exit_status_contradiction: false,
            timeout_flag_contradiction: false,
            conflicting_outputs: false,
            finished_after_deadline: false,
            user_interrupted: false,
            externally_terminated: false,
            configuration_changed: false,
            binary_revision_mismatch: false,
            nondeterministic_behavior: false,
        }
    }

    fn ids(observation: &SolverExecutionObservation) -> Vec<&'static str> {
        classify_solver_eventualities(observation)
            .unwrap()
            .into_iter()
            .map(|candidate| candidate.event_id)
            .collect()
    }

    #[test]
    fn maps_all_twenty_solver_execution_eventualities_without_promoting_results() {
        let mut o = observation();
        assert_eq!(ids(&o), vec!["E021", "E024"]);

        o.spawned = false;
        o.termination = ProcessTermination::Unknown;
        assert_eq!(ids(&o), vec!["E022"]);

        let mut o = observation();
        o.termination = ProcessTermination::Exited { code: 9 };
        o.unexpected_exit_code = true;
        assert_eq!(ids(&o), vec!["E021", "E029"]);
        o.process_crashed = true;
        assert_eq!(ids(&o), vec!["E021", "E023", "E029"]);

        let mut o = observation();
        o.stdout = b"s UNSATISFIABLE\n".to_vec();
        assert_eq!(ids(&o), vec!["E021", "E025"]);

        let mut o = observation();
        o.stdout = b"s UNKNOWN\n".to_vec();
        assert_eq!(ids(&o), vec!["E021", "E026"]);

        let mut o = observation();
        o.timed_out = true;
        assert_eq!(ids(&o), vec!["E021", "E027"]);

        let mut o = observation();
        o.memory_limit_exceeded = true;
        assert_eq!(ids(&o), vec!["E021", "E024", "E028"]);

        let mut o = observation();
        o.exit_status_contradiction = true;
        o.timeout_flag_contradiction = true;
        o.conflicting_outputs = true;
        o.finished_after_deadline = true;
        o.user_interrupted = true;
        o.externally_terminated = true;
        o.configuration_changed = true;
        o.binary_revision_mismatch = true;
        o.nondeterministic_behavior = true;
        let found = ids(&o);
        for id in [
            "E030", "E031", "E034", "E035", "E036", "E037", "E038", "E039", "E040",
        ] {
            assert!(found.contains(&id), "missing {id}: {found:?}");
        }

        let mut o = observation();
        o.stdout.clear();
        o.stderr.clear();
        assert_eq!(ids(&o), vec!["E021", "E032"]);

        let mut o = observation();
        o.stdout = b"not a solver status\n".to_vec();
        assert_eq!(ids(&o), vec!["E021", "E033"]);
    }

    #[test]
    fn candidate_occurrences_are_unique_and_non_promoting() {
        let mut o = observation();
        o.memory_limit_exceeded = true;
        let found = classify_solver_eventualities(&o).unwrap();
        assert_ne!(found[0].occurrence_id, found[1].occurrence_id);
        assert!(found
            .iter()
            .all(|item| item.verification_status == "UNVERIFIED"));
        assert!(found
            .iter()
            .all(|item| item.governance_decision == "PENDING"));
    }

    #[test]
    fn rejects_missing_or_malformed_provenance_before_classification() {
        let mut o = observation();
        o.evidence_refs.clear();
        assert!(classify_solver_eventualities(&o).is_err());

        let mut o = observation();
        o.input_sha256 = "not-a-digest".into();
        assert!(classify_solver_eventualities(&o).is_err());

        let mut o = observation();
        o.evidence_refs = vec!["mutable://latest".into()];
        assert!(classify_solver_eventualities(&o).is_err());
    }

    #[test]
    fn status_helper_does_not_upgrade_reported_status_to_verified() {
        assert_eq!(
            reported_status(b"s SAT\n").unwrap(),
            Some(ReportedSolverStatus::Sat)
        );
        assert_eq!(
            reported_status(b"s UNSAT\n").unwrap(),
            Some(ReportedSolverStatus::Unsat)
        );
        assert!(reported_status(b"s MAYBE\n").is_err());
    }
}
