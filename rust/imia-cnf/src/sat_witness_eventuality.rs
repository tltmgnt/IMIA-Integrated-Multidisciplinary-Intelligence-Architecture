//! E041-E052 SAT witness verification eventuality classification.
//!
//! This module validates a captured SAT assignment against an explicitly
//! supplied CNF formula. It does not launch a solver or independent checker,
//! and a local witness check is not an independent reproduction or theorem proof.

use crate::{solver_output::parse_sat_solver_output, Formula};
use std::collections::BTreeSet;

pub const SOURCE_COMPONENT: &str = "rust/imia-cnf/src/sat_witness_eventuality.rs";

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SatWitnessObservation {
    pub occurrence_id: String,
    pub source_commit: String,
    pub solver_identity: String,
    pub formula_sha256: String,
    pub expected_formula_sha256: String,
    pub evidence_refs: Vec<String>,
    pub formula: Formula,
    pub solver_output: String,
    /// Supervisor-captured parser panic/crash; never inferred from a parse error.
    pub parser_crashed: bool,
    /// Caller-captured evidence that the assignment satisfies a distinct formula.
    pub valid_for_different_formula: bool,
    /// Caller-captured evidence of multiple distinct satisfying assignments.
    pub multiple_satisfying_assignments: bool,
    /// Result of an actual Rust/C++ comparison, not a model prediction.
    pub rust_cpp_disagreement: bool,
    /// Whether the configured independent checker was available for this run.
    pub independent_checker_available: bool,
    /// Caller-captured contradictory values for one variable.
    pub contradictory_assignment_values: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SatWitnessEventCandidate {
    pub event_id: &'static str,
    pub occurrence_id: String,
    pub source_commit: String,
    pub source_component: &'static str,
    pub reason: &'static str,
    pub evidence_refs: Vec<String>,
    pub verification_status: &'static str,
    pub governance_decision: &'static str,
}

fn valid_hex(value: &str, length: usize) -> bool {
    value.len() == length && value.bytes().all(|byte| byte.is_ascii_hexdigit())
}

fn validate_observation(o: &SatWitnessObservation) -> Result<(), String> {
    if o.occurrence_id.trim().is_empty() {
        return Err("occurrence_id is required".into());
    }
    if !valid_hex(&o.source_commit, 40) {
        return Err("source_commit must be a full 40-character hexadecimal SHA".into());
    }
    if o.solver_identity.trim().is_empty() {
        return Err("solver_identity is required".into());
    }
    for digest in [&o.formula_sha256, &o.expected_formula_sha256] {
        if !valid_hex(digest, 64) {
            return Err("formula digests must be 64-character hexadecimal SHA-256 values".into());
        }
    }
    if o.evidence_refs.is_empty() {
        return Err("content-addressed evidence references are required".into());
    }
    let mut unique = BTreeSet::new();
    for reference in &o.evidence_refs {
        let digest = reference
            .strip_prefix("artifact:sha256:")
            .or_else(|| reference.strip_prefix("sha256:"))
            .ok_or_else(|| {
                "evidence references must be content-addressed SHA-256 artifacts".to_owned()
            })?;
        if !valid_hex(digest, 64) || digest.bytes().any(|b| b.is_ascii_uppercase()) {
            return Err("evidence references must use lowercase SHA-256 digests".into());
        }
        if !unique.insert(reference) {
            return Err("duplicate evidence reference".into());
        }
    }
    Ok(())
}

fn satisfies(formula: &Formula, assignment: &[bool]) -> bool {
    formula.clauses.iter().all(|clause| {
        clause.iter().any(|literal| {
            assignment
                .get(literal.variable_index)
                .is_some_and(|value| *value == literal.positive)
        })
    })
}

/// Emit only evidence-bound candidate events. E041 means this implementation's
/// local checker accepted the assignment for the supplied formula; it does not
/// establish independent verification or upgrade the solver's claim to proof.
pub fn classify_sat_witness_eventualities(
    o: &SatWitnessObservation,
) -> Result<Vec<SatWitnessEventCandidate>, String> {
    validate_observation(o)?;
    let mut events = Vec::new();
    let mut emit = |event_id, reason| {
        events.push(SatWitnessEventCandidate {
            event_id,
            occurrence_id: format!("{}:{event_id}", o.occurrence_id),
            source_commit: o.source_commit.clone(),
            source_component: SOURCE_COMPONENT,
            reason,
            evidence_refs: o.evidence_refs.clone(),
            verification_status: "UNVERIFIED",
            governance_decision: "PENDING",
        });
    };

    if o.formula_sha256 != o.expected_formula_sha256 {
        emit(
            "E047",
            "Witness formula digest does not match the expected formula identity.",
        );
    }
    if o.valid_for_different_formula {
        emit(
            "E048",
            "Caller-captured comparison establishes validity only for a different formula.",
        );
    }
    if o.parser_crashed {
        emit(
            "E050",
            "Supervisor evidence records a SAT witness parser crash.",
        );
    }
    if o.rust_cpp_disagreement {
        emit(
            "E051",
            "Actual Rust/C++ witness-check comparison produced different outcomes.",
        );
    }
    if !o.independent_checker_available {
        emit(
            "E052",
            "Configured independent witness checker was unavailable.",
        );
    }
    if o.multiple_satisfying_assignments {
        emit(
            "E049",
            "Evidence records multiple distinct satisfying assignments.",
        );
    }
    if o.contradictory_assignment_values {
        emit(
            "E046",
            "Captured assignment contains contradictory values for a variable.",
        );
    }

    match parse_sat_solver_output(&o.solver_output, o.formula.variable_count) {
        Ok(assignment) => {
            if o.formula_sha256 == o.expected_formula_sha256
                && !o.valid_for_different_formula
                && satisfies(&o.formula, &assignment)
            {
                emit("E041", "Complete assignment satisfies every clause of the supplied formula under the local checker.");
            } else if !satisfies(&o.formula, &assignment) {
                emit("E042", "Complete parsed assignment violates at least one clause of the supplied formula.");
            }
        }
        Err(error) => {
            let message = error.to_ascii_lowercase();
            if message.contains("missing") && message.contains("variable") {
                emit(
                    "E043",
                    "SAT assignment omits at least one declared variable.",
                );
            } else if message.contains("more than once") {
                emit("E044", "SAT assignment assigns a variable more than once.");
            } else if message.contains("outside formula range") {
                emit(
                    "E045",
                    "SAT assignment references a variable outside the formula range.",
                );
            }
        }
    }

    Ok(events)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::Literal;

    fn observation() -> SatWitnessObservation {
        SatWitnessObservation {
            occurrence_id: "witness-run-1".into(),
            source_commit: "a".repeat(40),
            solver_identity: "solver-x@1.0".into(),
            formula_sha256: "b".repeat(64),
            expected_formula_sha256: "b".repeat(64),
            evidence_refs: vec![format!("artifact:sha256:{}", "c".repeat(64))],
            formula: Formula {
                variable_count: 2,
                clauses: vec![vec![
                    Literal {
                        variable_index: 0,
                        positive: true,
                    },
                    Literal {
                        variable_index: 1,
                        positive: false,
                    },
                ]],
            },
            solver_output: "s SATISFIABLE\nv 1 -2 0\n".into(),
            parser_crashed: false,
            valid_for_different_formula: false,
            multiple_satisfying_assignments: false,
            rust_cpp_disagreement: false,
            independent_checker_available: true,
            contradictory_assignment_values: false,
        }
    }

    fn ids(o: &SatWitnessObservation) -> Vec<&'static str> {
        classify_sat_witness_eventualities(o)
            .unwrap()
            .into_iter()
            .map(|e| e.event_id)
            .collect()
    }

    #[test]
    fn classifies_valid_and_clause_violating_assignments() {
        let o = observation();
        assert_eq!(ids(&o), vec!["E041"]);
        let mut invalid = o;
        invalid.solver_output = "s SATISFIABLE\nv -1 2 0\n".into();
        assert_eq!(ids(&invalid), vec!["E042"]);
    }

    #[test]
    fn classifies_missing_duplicate_and_out_of_range_variables() {
        let mut o = observation();
        o.solver_output = "s SATISFIABLE\nv 1 0\n".into();
        assert_eq!(ids(&o), vec!["E043"]);
        let mut o = observation();
        o.solver_output = "s SATISFIABLE\nv 1 1 -2 0\n".into();
        assert_eq!(ids(&o), vec!["E044"]);
        let mut o = observation();
        o.solver_output = "s SATISFIABLE\nv 1 3 0\n".into();
        assert_eq!(ids(&o), vec!["E045"]);
    }

    #[test]
    fn preserves_formula_identity_and_external_observation_events() {
        let mut o = observation();
        o.formula_sha256 = "d".repeat(64);
        o.valid_for_different_formula = true;
        o.parser_crashed = true;
        o.multiple_satisfying_assignments = true;
        o.rust_cpp_disagreement = true;
        o.independent_checker_available = false;
        o.contradictory_assignment_values = true;
        let found = ids(&o);
        for expected in ["E046", "E047", "E048", "E049", "E050", "E051", "E052"] {
            assert!(found.contains(&expected), "missing {expected}: {found:?}");
        }
    }

    #[test]
    fn candidates_never_promote_to_verified_or_accepted() {
        let found = classify_sat_witness_eventualities(&observation()).unwrap();
        assert!(found.iter().all(|e| e.verification_status == "UNVERIFIED"));
        assert!(found.iter().all(|e| e.governance_decision == "PENDING"));
    }

    #[test]
    fn rejects_missing_or_malformed_provenance() {
        let mut o = observation();
        o.evidence_refs.clear();
        assert!(classify_sat_witness_eventualities(&o).is_err());
        let mut o = observation();
        o.source_commit = "short".into();
        assert!(classify_sat_witness_eventualities(&o).is_err());
    }
}
