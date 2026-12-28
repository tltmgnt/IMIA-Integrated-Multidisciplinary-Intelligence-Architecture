use std::{env, fs, process};

use imia_cnf::eventuality::{assess_dimacs_input, EventOccurrence, InputIntegrityExpectations};
use serde::Serialize;

#[derive(Serialize)]
struct AssessmentReport {
    schema: &'static str,
    status: &'static str,
    input_sha256: String,
    canonical_sha256: Option<String>,
    events: Vec<EventOccurrence>,
    parse_error: Option<String>,
    candidate_only: bool,
    evidence_promotion: &'static str,
}

fn run() -> Result<(), String> {
    let args: Vec<String> = env::args().collect();
    if args.len() != 2 && args.len() != 3 {
        return Err("Usage: imia-cnf-assess <input.cnf> [report.json]".into());
    }
    let input_path = &args[1];
    let raw = fs::read(input_path).map_err(|error| format!("cannot read {input_path}: {error}"))?;
    let assessment = assess_dimacs_input(&raw, &InputIntegrityExpectations::default());
    let report = AssessmentReport {
        schema: "imia-cnf-eventuality-assessment-v1",
        status: if assessment.formula.is_some() {
            "ASSESSED"
        } else {
            "INPUT_REJECTED"
        },
        input_sha256: assessment.input_sha256,
        canonical_sha256: assessment.canonical_sha256,
        events: assessment.events,
        parse_error: assessment.parse_error,
        candidate_only: true,
        evidence_promotion: "NOT_AUTHORIZED",
    };
    let json = serde_json::to_string_pretty(&report)
        .map_err(|error| format!("cannot serialize assessment report: {error}"))?;
    if let Some(destination) = args.get(2) {
        fs::write(destination, format!("{json}\n"))
            .map_err(|error| format!("cannot write {destination}: {error}"))?;
    } else {
        println!("{json}");
    }
    Ok(())
}

fn main() {
    if let Err(error) = run() {
        eprintln!("{error}");
        process::exit(2);
    }
}
