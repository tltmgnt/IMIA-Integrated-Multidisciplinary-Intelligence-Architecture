use std::{env, fs, process, time::Instant};

use imia_cnf::{
    certificate::{sha256_hex, verify_cnf_certificate_json, VerifiedCertificate},
    drat::{verify_drat, verify_drat_adjudicated},
    parse_assignment, parse_dimacs,
    solver_output::parse_sat_solver_output,
    verify_assignment, verify_lean_fixtures,
};
use serde::Serialize;

#[derive(Serialize)]
struct TreeDecompositionReport {
    schema: &'static str,
    status: &'static str,
    claim: &'static str,
    checker_version: &'static str,
    source_dimacs_sha256: String,
    certificate_sha256: String,
    graph_kind: Option<String>,
    graph_sha256: Option<String>,
    vertex_count: Option<usize>,
    edge_count: Option<usize>,
    width_upper_bound: Option<usize>,
    verification_time_ms: u128,
    rejection_reason: Option<String>,
}

fn tree_decomposition_report(
    result: Result<VerifiedCertificate, String>,
    dimacs: &[u8],
    certificate: &[u8],
    elapsed_ms: u128,
) -> (TreeDecompositionReport, i32) {
    let source_hash = sha256_hex(dimacs);
    let certificate_hash = sha256_hex(certificate);
    match result {
        Ok(verified) => (
            TreeDecompositionReport {
                schema: "imia-tree-decomposition-verification-report-v1",
                status: "accepted_upper_bound",
                claim: "The supplied decomposition is valid; reported width is an upper bound on treewidth, not an optimality or exact-treewidth proof.",
                checker_version: env!("CARGO_PKG_VERSION"),
                source_dimacs_sha256: source_hash,
                certificate_sha256: certificate_hash,
                graph_kind: Some(verified.graph_kind),
                graph_sha256: Some(verified.graph_sha256),
                vertex_count: Some(verified.vertex_count),
                edge_count: Some(verified.edge_count),
                width_upper_bound: Some(verified.width),
                verification_time_ms: elapsed_ms,
                rejection_reason: None,
            },
            0,
        ),
        Err(reason) => (
            TreeDecompositionReport {
                schema: "imia-tree-decomposition-verification-report-v1",
                status: "rejected",
                claim: "No treewidth upper-bound claim is accepted.",
                checker_version: env!("CARGO_PKG_VERSION"),
                source_dimacs_sha256: source_hash,
                certificate_sha256: certificate_hash,
                graph_kind: None,
                graph_sha256: None,
                vertex_count: None,
                edge_count: None,
                width_upper_bound: None,
                verification_time_ms: elapsed_ms,
                rejection_reason: Some(reason),
            },
            1,
        ),
    }
}

fn write_report(report: &TreeDecompositionReport, destination: Option<&str>) -> Result<(), String> {
    let json = serde_json::to_string_pretty(report)
        .map_err(|error| format!("cannot serialize verification report: {error}"))?;
    if let Some(path) = destination {
        fs::write(path, format!("{json}\n"))
            .map_err(|error| format!("cannot write report {path}: {error}"))?;
    } else {
        println!("{json}");
    }
    Ok(())
}

fn verify_tree_decomposition_command(args: &[String]) -> Result<i32, String> {
    if args.len() < 5 || args[3] != "--dimacs" {
        return Err(
            "Usage: imia-cnf verify-tree-decomposition <certificate.json> --dimacs <file.cnf> [--report <report.json>]".into(),
        );
    }
    let certificate_path = &args[2];
    let dimacs_path = &args[4];
    let mut report_path: Option<&str> = None;
    if args.len() != 5 {
        if args.len() != 7 || args[5] != "--report" {
            return Err(
                "Usage: imia-cnf verify-tree-decomposition <certificate.json> --dimacs <file.cnf> [--report <report.json>]".into(),
            );
        }
        report_path = Some(&args[6]);
    }

    let certificate_bytes = fs::read(certificate_path)
        .map_err(|error| format!("cannot read {certificate_path}: {error}"))?;
    let certificate_text = std::str::from_utf8(&certificate_bytes)
        .map_err(|error| format!("certificate is not UTF-8: {error}"))?;
    let dimacs_bytes =
        fs::read(dimacs_path).map_err(|error| format!("cannot read {dimacs_path}: {error}"))?;

    let started = Instant::now();
    let result = verify_cnf_certificate_json(certificate_text, &dimacs_bytes);
    let elapsed_ms = started.elapsed().as_millis();
    let (report, exit_code) =
        tree_decomposition_report(result, &dimacs_bytes, &certificate_bytes, elapsed_ms);
    write_report(&report, report_path)?;
    Ok(exit_code)
}

fn verify_sat_output_command(args: &[String]) -> Result<i32, String> {
    if args.len() != 4 {
        return Err("Usage: imia-cnf verify-sat-output <file.cnf> <solver-output.txt>".into());
    }
    let dimacs = fs::read_to_string(&args[2])
        .map_err(|error| format!("cannot read {}: {error}", args[2]))?;
    let output = fs::read_to_string(&args[3])
        .map_err(|error| format!("cannot read {}: {error}", args[3]))?;
    let formula = parse_dimacs(&dimacs).map_err(|error| error.to_string())?;
    if !imia_cnf::is_well_formed(&formula) {
        return Err("formula contains an out-of-range variable index".into());
    }
    let assignment = parse_sat_solver_output(&output, formula.variable_count)?;
    Ok(if verify_assignment(&formula, &assignment) {
        0
    } else {
        1
    })
}

fn verify_drat_command(args: &[String]) -> Result<i32, String> {
    if args.len() != 4 && args.len() != 6 {
        return Err(
            "Usage: imia-cnf verify-drat <file.cnf> <proof.drat> [--source-sha256 <hex>]".into(),
        );
    }
    let cnf = fs::read(&args[2]).map_err(|e| format!("cannot read {}: {e}", args[2]))?;
    let proof = fs::read(&args[3]).map_err(|e| format!("cannot read {}: {e}", args[3]))?;
    let expected = if args.len() == 6 {
        if args[4] != "--source-sha256" {
            return Err("expected --source-sha256".into());
        }
        Some(args[5].as_str())
    } else {
        None
    };
    let report = verify_drat(&cnf, &proof, expected).map_err(|e| e.to_string())?;
    println!(
        "{}",
        serde_json::to_string_pretty(&report).map_err(|e| e.to_string())?
    );
    Ok(0)
}

fn verify_drat_adjudicated_command(args: &[String]) -> Result<i32, String> {
    if args.len() != 4 && args.len() != 6 {
        return Err(
            "Usage: imia-cnf verify-drat-adjudicated <file.cnf> <proof.drat> [--source-sha256 <hex>]".into(),
        );
    }
    let cnf = fs::read(&args[2]).map_err(|e| format!("cannot read {}: {e}", args[2]))?;
    let proof = fs::read(&args[3]).map_err(|e| format!("cannot read {}: {e}", args[3]))?;
    let expected = if args.len() == 6 {
        if args[4] != "--source-sha256" {
            return Err("expected --source-sha256".into());
        }
        Some(args[5].as_str())
    } else {
        None
    };
    let report = verify_drat_adjudicated(&cnf, &proof, expected).map_err(|e| e.to_string())?;
    println!(
        "{}",
        serde_json::to_string_pretty(&report).map_err(|e| e.to_string())?
    );
    Ok(
        if report.adjudication.outcome
            == imia_cnf::drat_adjudication::ProofOutcome::ValidCompleteRefutation
        {
            0
        } else {
            2
        },
    )
}

fn run() -> Result<i32, String> {
    let args: Vec<String> = env::args().collect();
    if args.len() == 3 && args[1] == "verify-lean-fixtures" {
        let input = fs::read_to_string(&args[2])
            .map_err(|error| format!("cannot read {}: {error}", args[2]))?;
        let count = verify_lean_fixtures(&input)?;
        println!("VERIFIED {count} Lean-generated CNF fixtures");
        return Ok(0);
    }
    if args.get(1).map(String::as_str) == Some("verify-tree-decomposition") {
        return verify_tree_decomposition_command(&args);
    }
    if args.get(1).map(String::as_str) == Some("verify-drat") {
        return verify_drat_command(&args);
    }
    if args.get(1).map(String::as_str) == Some("verify-drat-adjudicated") {
        return verify_drat_adjudicated_command(&args);
    }
    if args.get(1).map(String::as_str) == Some("verify-sat-output") {
        return verify_sat_output_command(&args);
    }
    if args.len() != 5 || args[1] != "verify" || args[3] != "--assignment" {
        return Err(
            "Usage: imia-cnf verify <file.cnf> --assignment <signed-literals>\n       imia-cnf verify-lean-fixtures <fixture-file>\n       imia-cnf verify-tree-decomposition <certificate.json> --dimacs <file.cnf> [--report <report.json>]\n       imia-cnf verify-sat-output <file.cnf> <solver-output.txt>\n       imia-cnf verify-drat <file.cnf> <proof.drat> [--source-sha256 <hex>]\n       imia-cnf verify-drat-adjudicated <file.cnf> <proof.drat> [--source-sha256 <hex>]".into(),
        );
    }

    let input = fs::read_to_string(&args[2])
        .map_err(|error| format!("cannot read {}: {error}", args[2]))?;
    let formula = parse_dimacs(&input).map_err(|error| error.to_string())?;
    let assignment = parse_assignment(&args[4], formula.variable_count)?;
    if !imia_cnf::is_well_formed(&formula) {
        return Err("formula contains an out-of-range variable index".into());
    }
    Ok(if verify_assignment(&formula, &assignment) {
        0
    } else {
        1
    })
}

fn main() {
    match run() {
        Ok(0) => {
            if env::args().nth(1).as_deref() == Some("verify") {
                println!("ACCEPTED");
            }
        }
        Ok(1) => {
            if env::args().nth(1).as_deref() == Some("verify") {
                println!("REJECTED");
            }
            process::exit(1);
        }
        Ok(code) => process::exit(code),
        Err(error) => {
            eprintln!("{error}");
            process::exit(2);
        }
    }
}

#[cfg(test)]
mod report_tests {
    use super::*;

    #[test]
    fn accepted_report_states_upper_bound_only() {
        let verified = VerifiedCertificate {
            graph_kind: "primal".into(),
            vertex_count: 3,
            edge_count: 2,
            width: 1,
            graph_sha256: "a".repeat(64),
            source_dimacs_sha256: Some("b".repeat(64)),
        };
        let (report, exit_code) =
            tree_decomposition_report(Ok(verified), b"dimacs", b"certificate", 7);
        assert_eq!(exit_code, 0);
        assert_eq!(report.status, "accepted_upper_bound");
        assert!(report.claim.contains("not an optimality"));
        assert_eq!(report.width_upper_bound, Some(1));
        assert!(report.rejection_reason.is_none());
    }

    #[test]
    fn rejected_report_never_emits_a_width_claim() {
        let (report, exit_code) =
            tree_decomposition_report(Err("invalid decomposition".into()), b"dimacs", b"bad", 2);
        assert_eq!(exit_code, 1);
        assert_eq!(report.status, "rejected");
        assert_eq!(report.width_upper_bound, None);
        assert_eq!(
            report.rejection_reason.as_deref(),
            Some("invalid decomposition")
        );
    }
}
