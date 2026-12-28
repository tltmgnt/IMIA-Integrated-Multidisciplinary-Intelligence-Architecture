//! E001-E020 CNF input-integrity assessment.
//!
//! This module classifies observable input conditions and emits immutable event
//! candidates with byte-digest evidence. Persistence remains the responsibility
//! of the existing ResearchEventStore adapter; this module creates no event store.
use crate::{parse_dimacs, Formula};
use serde::Serialize;
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, BTreeSet, HashSet};

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct InputIntegrityExpectations {
    pub expected_sha256: Option<String>,
    pub captured_sha256: Option<String>,
    pub expected_variable_count: Option<usize>,
    pub expected_clause_width_histogram: Option<BTreeMap<usize, usize>>,
    pub expected_literal_count: Option<usize>,
    pub equivalent_encoding: Option<Vec<u8>>,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct EventOccurrence {
    pub event_id: &'static str,
    pub evidence: Vec<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct InputAssessment {
    pub input_sha256: String,
    pub canonical_sha256: Option<String>,
    pub formula: Option<Formula>,
    pub events: Vec<EventOccurrence>,
    pub parse_error: Option<String>,
}

fn sha256(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect()
}

fn emit(events: &mut Vec<EventOccurrence>, event_id: &'static str, evidence: Vec<String>) {
    events.push(EventOccurrence { event_id, evidence });
}

fn canonical_dimacs(formula: &Formula) -> Result<Vec<u8>, String> {
    let mut output = format!(
        "p cnf {} {}\n",
        formula.variable_count,
        formula.clauses.len()
    );
    for clause in &formula.clauses {
        for literal in clause {
            let variable = literal.variable_index.checked_add(1).ok_or_else(|| {
                "variable index overflow during canonical serialization".to_owned()
            })?;
            let signed = i64::try_from(variable)
                .map_err(|_| "variable index exceeds DIMACS signed integer range".to_owned())?;
            if literal.positive {
                output.push_str(&format!("{signed} "));
            } else {
                output.push_str(&format!("-{signed} "));
            }
        }
        output.push_str("0\n");
    }
    Ok(output.into_bytes())
}

fn clause_histogram(formula: &Formula) -> BTreeMap<usize, usize> {
    let mut histogram = BTreeMap::new();
    for clause in &formula.clauses {
        *histogram.entry(clause.len()).or_insert(0) += 1;
    }
    histogram
}

fn literal_count(formula: &Formula) -> usize {
    formula.clauses.iter().map(Vec::len).sum()
}

fn classify_parse_error(message: &str) -> &'static str {
    if message.contains("outside declared variable range") {
        "E009"
    } else if message.contains("invalid literal token")
        || message.contains("missing terminating zero")
    {
        "E010"
    } else if message.contains("more clauses than declared") || message.contains("header declares")
    {
        "E012"
    } else {
        "E011"
    }
}

/// Assess a raw DIMACS byte sequence against optional capture and manifest metadata.
///
/// The classifier never repairs or rewrites the supplied bytes. A canonical
/// serialization is returned only as a separate comparison artifact.
pub fn assess_dimacs_input(
    raw: &[u8],
    expectations: &InputIntegrityExpectations,
) -> InputAssessment {
    let input_sha256 = sha256(raw);
    let mut events = Vec::new();

    if let Some(expected) = expectations.expected_sha256.as_deref() {
        if !expected.eq_ignore_ascii_case(&input_sha256) {
            emit(
                &mut events,
                "E016",
                vec![
                    format!("expected_sha256={expected}"),
                    format!("actual_sha256={input_sha256}"),
                ],
            );
        }
    }
    if let Some(captured) = expectations.captured_sha256.as_deref() {
        if !captured.eq_ignore_ascii_case(&input_sha256) {
            emit(
                &mut events,
                "E017",
                vec![
                    format!("captured_sha256={captured}"),
                    format!("current_sha256={input_sha256}"),
                ],
            );
        }
    }

    if std::str::from_utf8(raw).is_err() || raw.iter().any(|byte| !byte.is_ascii()) {
        emit(
            &mut events,
            "E020",
            vec![
                "DIMACS profile requires ASCII input bytes".into(),
                format!("input_sha256={input_sha256}"),
            ],
        );
        return InputAssessment {
            input_sha256,
            canonical_sha256: None,
            formula: None,
            events,
            parse_error: Some("unsupported non-ASCII or invalid UTF-8 encoding".into()),
        };
    }

    let text = std::str::from_utf8(raw).expect("ASCII is valid UTF-8");
    let formula = match parse_dimacs(text) {
        Ok(formula) => formula,
        Err(error) => {
            let event_id = classify_parse_error(&error.message);
            emit(
                &mut events,
                event_id,
                vec![
                    format!("line={}", error.line),
                    format!("diagnostic={}", error.message),
                    format!("input_sha256={input_sha256}"),
                ],
            );
            return InputAssessment {
                input_sha256,
                canonical_sha256: None,
                formula: None,
                events,
                parse_error: Some(error.to_string()),
            };
        }
    };

    emit(
        &mut events,
        "E001",
        vec![
            format!("input_sha256={input_sha256}"),
            format!("variables={}", formula.variable_count),
            format!("clauses={}", formula.clauses.len()),
        ],
    );

    if formula.variable_count == 0 && formula.clauses.is_empty() {
        emit(&mut events, "E002", vec!["empty_formula=true".into()]);
    }
    if formula.clauses.iter().any(Vec::is_empty) {
        emit(
            &mut events,
            "E003",
            vec!["contains_empty_clause=true".into()],
        );
    }
    if formula.variable_count == 0 {
        emit(&mut events, "E004", vec!["variable_count=0".into()]);
    }
    if formula.clauses.is_empty() {
        emit(&mut events, "E005", vec!["clause_count=0".into()]);
    }

    let mut duplicate_literal_clauses = 0usize;
    let mut tautological_clauses = 0usize;
    let mut seen_clauses = HashSet::new();
    let mut duplicate_clauses = 0usize;
    for clause in &formula.clauses {
        let mut seen_literals = BTreeSet::new();
        let mut polarities = BTreeMap::<usize, (bool, bool)>::new();
        for literal in clause {
            if !seen_literals.insert((literal.variable_index, literal.positive)) {
                duplicate_literal_clauses += 1;
            }
            let entry = polarities.entry(literal.variable_index).or_default();
            if literal.positive {
                entry.0 = true;
            } else {
                entry.1 = true;
            }
        }
        if polarities
            .values()
            .any(|(positive, negative)| *positive && *negative)
        {
            tautological_clauses += 1;
        }
        let mut normalized = clause
            .iter()
            .map(|literal| (literal.variable_index, literal.positive))
            .collect::<Vec<_>>();
        normalized.sort_unstable();
        if !seen_clauses.insert(normalized) {
            duplicate_clauses += 1;
        }
    }
    if duplicate_literal_clauses > 0 {
        emit(
            &mut events,
            "E006",
            vec![format!(
                "clauses_with_duplicate_literals={duplicate_literal_clauses}"
            )],
        );
    }
    if duplicate_clauses > 0 {
        emit(
            &mut events,
            "E007",
            vec![format!("duplicate_clauses={duplicate_clauses}")],
        );
    }
    if tautological_clauses > 0 {
        emit(
            &mut events,
            "E008",
            vec![format!("tautological_clauses={tautological_clauses}")],
        );
    }

    if let Some(expected) = expectations.expected_variable_count {
        if expected != formula.variable_count {
            emit(
                &mut events,
                "E013",
                vec![
                    format!("expected_variable_count={expected}"),
                    format!("actual_variable_count={}", formula.variable_count),
                ],
            );
        }
    }

    let histogram = clause_histogram(&formula);
    if let Some(expected) = expectations.expected_clause_width_histogram.as_ref() {
        if expected != &histogram {
            emit(
                &mut events,
                "E014",
                vec![
                    format!("expected_histogram={expected:?}"),
                    format!("actual_histogram={histogram:?}"),
                ],
            );
        }
    }

    let actual_literals = literal_count(&formula);
    if let Some(expected) = expectations.expected_literal_count {
        if expected != actual_literals {
            emit(
                &mut events,
                "E015",
                vec![
                    format!("expected_literal_count={expected}"),
                    format!("actual_literal_count={actual_literals}"),
                ],
            );
        }
    }

    if let Some(other_bytes) = expectations.equivalent_encoding.as_deref() {
        if let Ok(other_text) = std::str::from_utf8(other_bytes) {
            if let Ok(other_formula) = parse_dimacs(other_text) {
                if other_formula == formula && other_bytes != raw {
                    emit(
                        &mut events,
                        "E018",
                        vec![
                            format!("input_sha256={input_sha256}"),
                            format!("equivalent_encoding_sha256={}", sha256(other_bytes)),
                        ],
                    );
                }
            }
        }
    }

    let canonical = canonical_dimacs(&formula).ok();
    let canonical_sha256 = canonical.as_deref().map(sha256);
    if canonical.as_deref() != Some(raw) {
        emit(
            &mut events,
            "E019",
            vec![
                format!("input_sha256={input_sha256}"),
                format!(
                    "canonical_sha256={}",
                    canonical_sha256.as_deref().unwrap_or("unavailable")
                ),
            ],
        );
    }

    InputAssessment {
        input_sha256,
        canonical_sha256,
        formula: Some(formula),
        events,
        parse_error: None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ids(assessment: &InputAssessment) -> Vec<&'static str> {
        assessment
            .events
            .iter()
            .map(|event| event.event_id)
            .collect()
    }

    #[test]
    fn valid_cnf_and_empty_semantics_are_classified() {
        let valid = assess_dimacs_input(
            b"p cnf 2 1\n1 -2 0\n",
            &InputIntegrityExpectations::default(),
        );
        assert!(ids(&valid).contains(&"E001"));
        assert!(!ids(&valid).contains(&"E019"));

        let empty = assess_dimacs_input(b"p cnf 0 0\n", &InputIntegrityExpectations::default());
        assert!(ids(&empty).contains(&"E002"));
        assert!(ids(&empty).contains(&"E004"));
        assert!(ids(&empty).contains(&"E005"));

        let zero_variables =
            assess_dimacs_input(b"p cnf 0 1\n0\n", &InputIntegrityExpectations::default());
        assert!(ids(&zero_variables).contains(&"E003"));
        assert!(ids(&zero_variables).contains(&"E004"));
    }

    #[test]
    fn duplicate_tautological_and_duplicate_clause_conditions_are_distinct() {
        let input = b"p cnf 2 3\n1 1 -1 0\n2 0\n2 0\n";
        let assessment = assess_dimacs_input(input, &InputIntegrityExpectations::default());
        let found = ids(&assessment);
        assert!(found.contains(&"E006"));
        assert!(found.contains(&"E007"));
        assert!(found.contains(&"E008"));
    }

    #[test]
    fn malformed_dimacs_failures_map_to_catalog_ids() {
        let header =
            assess_dimacs_input(b"p cnf x 1\n1 0\n", &InputIntegrityExpectations::default());
        assert!(ids(&header).contains(&"E011"));

        let count =
            assess_dimacs_input(b"p cnf 1 2\n1 0\n", &InputIntegrityExpectations::default());
        assert!(ids(&count).contains(&"E012"));

        let range =
            assess_dimacs_input(b"p cnf 1 1\n2 0\n", &InputIntegrityExpectations::default());
        assert!(ids(&range).contains(&"E009"));

        let literal =
            assess_dimacs_input(b"p cnf 1 1\nx 0\n", &InputIntegrityExpectations::default());
        assert!(ids(&literal).contains(&"E010"));
    }

    #[test]
    fn metadata_mismatches_are_explicit_and_digest_bound() {
        let raw = b"p cnf 2 1\n1 -2 0\n";
        let expectations = InputIntegrityExpectations {
            expected_sha256: Some("0".repeat(64)),
            captured_sha256: Some("f".repeat(64)),
            expected_variable_count: Some(3),
            expected_clause_width_histogram: Some(BTreeMap::from([(1, 1)])),
            expected_literal_count: Some(1),
            ..InputIntegrityExpectations::default()
        };
        let assessment = assess_dimacs_input(raw, &expectations);
        let found = ids(&assessment);
        for id in ["E013", "E014", "E015", "E016", "E017"] {
            assert!(found.contains(&id), "missing {id}");
        }
    }

    #[test]
    fn equivalent_and_noncanonical_encodings_preserve_original_identity() {
        let raw = b"c comment\np cnf 1 1\n1 0\n";
        let alternate = b"p cnf 1 1\n1 0\n";
        let expectations = InputIntegrityExpectations {
            equivalent_encoding: Some(alternate.to_vec()),
            ..InputIntegrityExpectations::default()
        };
        let assessment = assess_dimacs_input(raw, &expectations);
        let found = ids(&assessment);
        assert!(found.contains(&"E018"));
        assert!(found.contains(&"E019"));
        assert_eq!(assessment.input_sha256, sha256(raw));
        assert_ne!(
            assessment.canonical_sha256.as_deref(),
            Some(assessment.input_sha256.as_str())
        );
    }

    #[test]
    fn unsupported_encoding_is_rejected_without_reinterpretation() {
        let assessment = assess_dimacs_input(
            b"p cnf 1 1\n\xff 0\n",
            &InputIntegrityExpectations::default(),
        );
        assert!(ids(&assessment).contains(&"E020"));
        assert!(assessment.formula.is_none());
    }
}
