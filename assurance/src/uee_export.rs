//! Deterministic exporter for the UEE IMIA coverage contract v1.0.0.
//!
//! IMIA remains authoritative for its catalog, applicability, journal, evidence,
//! and governance. This module emits a read-only interchange snapshot only.

use std::fmt::Write as _;
use crate::eventuality::{coverage_report, CoverageStatus, EventCoverage};

pub const UEE_COVERAGE_SCHEMA_VERSION: &str = "1.0.0";

fn full_sha(value: &str) -> bool {
    value.len() == 40 && value.bytes().all(|byte| byte.is_ascii_hexdigit())
}

fn valid_event_id(value: &str) -> bool {
    value == "UNCLASSIFIED"
        || value
            .strip_prefix('E')
            .filter(|number| {
                number.len() == 3 && number.bytes().all(|byte| byte.is_ascii_digit())
            })
            .and_then(|number| number.parse::<u16>().ok())
            .is_some_and(|number| (1..=160).contains(&number))
}

fn json_string(value: &str) -> String {
    let mut output = String::from("\"");
    for character in value.chars() {
        match character {
            '"' => output.push_str("\\\""),
            '\\' => output.push_str("\\\\"),
            '\n' => output.push_str("\\n"),
            '\r' => output.push_str("\\r"),
            '\t' => output.push_str("\\t"),
            '\u{08}' => output.push_str("\\b"),
            '\u{0c}' => output.push_str("\\f"),
            control if control < '\u{20}' => {
                let _ = write!(output, "\\u{:04x}", control as u32);
            }
            other => output.push(other),
        }
    }
    output.push('"');
    output
}

fn status(value: CoverageStatus) -> &'static str {
    match value {
        CoverageStatus::NotImplemented => "NOT_IMPLEMENTED",
        CoverageStatus::NotTested => "NOT_TESTED",
        CoverageStatus::Pass => "PASS",
        CoverageStatus::Fail => "FAIL",
        CoverageStatus::Blocked => "BLOCKED",
        CoverageStatus::NotApplicable => "NOT_APPLICABLE",
    }
}

fn optional_string_field(name: &str, value: Option<&str>) -> String {
    value.map_or_else(String::new, |value| {
        format!(",{}:{}", json_string(name), json_string(value))
    })
}

fn serialize_event(event: &EventCoverage) -> String {
    let mut output = format!(
        "{{\"event_id\":{},\"applicable\":{},\"detection\":{},\"classification\":{},\"handling\":{},\"evidence\":{},\"recovery\":{},\"governance\":{}",
        json_string(&event.event_id),
        event.applicable,
        json_string(status(event.detection)),
        json_string(status(event.classification)),
        json_string(status(event.handling)),
        json_string(status(event.evidence)),
        json_string(status(event.recovery)),
        json_string(status(event.governance)),
    );
    output.push_str(&optional_string_field("exclusion_reason", event.exclusion_reason.as_deref()));
    output.push_str(&optional_string_field("implementation_ref", event.implementation_ref.as_deref()));
    output.push_str(&optional_string_field("test_ref", event.test_ref.as_deref()));
    output.push_str(&optional_string_field("tested_commit", event.tested_commit.as_deref()));
    output.push('}');
    output
}

/// Export validated IMIA coverage as deterministic UEE interchange JSON.
///
/// A source PASS remains a host-reported PASS. The exporter does not fabricate
/// evidence digests or promote records into UEE's stronger Verified status.
pub fn export_uee_coverage_v1(
    events: &[EventCoverage],
    taxonomy_version: &str,
    source_repository: &str,
    source_commit: &str,
) -> Result<String, String> {
    if taxonomy_version.trim().is_empty() || source_repository.trim().is_empty() {
        return Err("taxonomy_version and source_repository are required".into());
    }
    if !full_sha(source_commit) {
        return Err("source_commit must be a full 40-character hexadecimal SHA".into());
    }

    // Reuse IMIA's authoritative coverage validator, including duplicate IDs,
    // applicability exclusions, PASS references, and tested-commit checks.
    coverage_report(events)?;
    for event in events {
        if !valid_event_id(&event.event_id) {
            return Err(format!("event ID is outside the UEE v1 namespace: {}", event.event_id));
        }
    }

    let rows = events.iter().map(serialize_event).collect::<Vec<_>>().join(",");
    Ok(format!(
        "{{\"schema_version\":{},\"taxonomy_version\":{},\"source_repository\":{},\"source_commit\":{},\"events\":[{}]}}",
        json_string(UEE_COVERAGE_SCHEMA_VERSION),
        json_string(taxonomy_version),
        json_string(source_repository),
        json_string(source_commit),
        rows,
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn applicable_pass() -> EventCoverage {
        EventCoverage {
            event_id: "E001".into(),
            applicable: true,
            detection: CoverageStatus::Pass,
            classification: CoverageStatus::NotTested,
            handling: CoverageStatus::Blocked,
            evidence: CoverageStatus::NotTested,
            recovery: CoverageStatus::NotTested,
            governance: CoverageStatus::NotTested,
            exclusion_reason: None,
            implementation_ref: Some("assurance/src/eventuality.rs".into()),
            test_ref: Some("coverage::pass_case".into()),
            tested_commit: Some("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa".into()),
        }
    }

    fn excluded() -> EventCoverage {
        EventCoverage {
            event_id: "E002".into(),
            applicable: false,
            detection: CoverageStatus::NotApplicable,
            classification: CoverageStatus::NotApplicable,
            handling: CoverageStatus::NotApplicable,
            evidence: CoverageStatus::NotApplicable,
            recovery: CoverageStatus::NotApplicable,
            governance: CoverageStatus::NotApplicable,
            exclusion_reason: Some("The event is outside the declared host-system boundary.".into()),
            implementation_ref: None,
            test_ref: None,
            tested_commit: None,
        }
    }

    #[test]
    fn emits_contract_v1_with_status_and_applicability_preserved() {
        let json = export_uee_coverage_v1(
            &[applicable_pass(), excluded()],
            "imia-eventualities-v1",
            "tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture",
            "ffffffffffffffffffffffffffffffffffffffff",
        ).unwrap();

        assert!(json.contains("\"schema_version\":\"1.0.0\""));
        assert!(json.contains("\"detection\":\"PASS\""));
        assert!(json.contains("\"applicable\":false"));
        assert!(json.contains("\"exclusion_reason\":\"The event is outside the declared host-system boundary.\""));
        assert!(json.contains("\"tested_commit\":\"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\""));
        assert!(!json.contains("\"uee_verified\""));
    }

    #[test]
    fn rejects_partial_exclusion_and_missing_exclusion_reason() {
        let mut partial = excluded();
        partial.recovery = CoverageStatus::NotTested;
        assert!(export_uee_coverage_v1(
            &[partial],
            "v1",
            "owner/repo",
            &"f".repeat(40),
        ).is_err());

        let mut no_reason = excluded();
        no_reason.exclusion_reason = None;
        assert!(export_uee_coverage_v1(
            &[no_reason],
            "v1",
            "owner/repo",
            &"f".repeat(40),
        ).is_err());
    }

    #[test]
    fn rejects_pass_without_test_provenance() {
        let mut event = applicable_pass();
        event.tested_commit = None;
        assert!(export_uee_coverage_v1(
            &[event],
            "v1",
            "owner/repo",
            &"f".repeat(40),
        ).is_err());
    }

    #[test]
    fn rejects_unpadded_event_ids_that_uee_schema_would_reject() {
        let mut event = applicable_pass();
        event.event_id = "E1".into();
        assert!(export_uee_coverage_v1(
            &[event],
            "v1",
            "owner/repo",
            &"f".repeat(40),
        ).is_err());
    }

    #[test]
    fn rejects_invalid_source_commit_and_event_id() {
        assert!(export_uee_coverage_v1(&[], "v1", "owner/repo", "main").is_err());
        let mut event = applicable_pass();
        event.event_id = "invented-event".into();
        assert!(export_uee_coverage_v1(
            &[event],
            "v1",
            "owner/repo",
            &"f".repeat(40),
        ).is_err());
    }

    #[test]
    fn exporter_matches_shared_uee_v1_fixture_byte_for_byte() {
        let actual = export_uee_coverage_v1(
            &[applicable_pass(), excluded()],
            "imia-eventualities-v1",
            "tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture",
            "ffffffffffffffffffffffffffffffffffffffff",
        ).unwrap();
        let expected = include_str!("../tests/fixtures/imia-coverage-export.v1.json").trim();
        assert_eq!(actual, expected);
    }

    #[test]
    fn escapes_json_control_characters() {
        let mut event = excluded();
        event.exclusion_reason = Some("line one\nline two\t\"quoted\"".into());
        let json = export_uee_coverage_v1(
            &[event],
            "v1",
            "owner/repo",
            &"f".repeat(40),
        ).unwrap();
        assert!(json.contains("line one\\nline two\\t\\\"quoted\\\""));
    }
}
