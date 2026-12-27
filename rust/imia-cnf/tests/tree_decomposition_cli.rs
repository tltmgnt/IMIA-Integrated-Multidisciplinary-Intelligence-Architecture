use std::{
    fs,
    path::PathBuf,
    process::{Command, Output},
    sync::atomic::{AtomicUsize, Ordering},
};

use imia_cnf::{
    build_cnf_graphs,
    certificate::{graph_sha256, sha256_hex},
    parse_dimacs,
};

const DIMACS: &[u8] = b"p cnf 3 2\n1 2 0\n-2 3 0\n";
static NEXT_ID: AtomicUsize = AtomicUsize::new(0);

struct TestDir(PathBuf);

impl TestDir {
    fn new() -> Self {
        let id = NEXT_ID.fetch_add(1, Ordering::Relaxed);
        let path = std::env::temp_dir().join(format!("imia-cnf-cli-{}-{id}", std::process::id()));
        fs::create_dir_all(&path).expect("create test directory");
        Self(path)
    }

    fn file(&self, name: &str) -> PathBuf {
        self.0.join(name)
    }
}

impl Drop for TestDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn certificate(width: usize) -> String {
    let formula = parse_dimacs(std::str::from_utf8(DIMACS).unwrap()).unwrap();
    let graph = build_cnf_graphs(&formula).unwrap().primal;
    serde_json::json!({
        "format": "imia-tree-decomposition-v1",
        "graph": {
            "kind": "primal",
            "vertex_count": graph.vertex_count(),
            "adjacency": graph.adjacency.clone(),
            "source_dimacs_sha256": sha256_hex(DIMACS),
            "graph_sha256": graph_sha256(&graph)
        },
        "decomposition": {
            "bags": [[0, 1], [1, 2]],
            "tree_edges": [[0, 1]],
            "width": width
        },
        "provenance": {"generator": "integration-test"}
    })
    .to_string()
}

fn run(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_imia-cnf"))
        .args(args)
        .output()
        .expect("run imia-cnf CLI")
}

#[test]
fn accepted_certificate_writes_a_source_bound_upper_bound_report() {
    let dir = TestDir::new();
    let dimacs = dir.file("input.cnf");
    let cert = dir.file("certificate.json");
    let report = dir.file("report.json");
    fs::write(&dimacs, DIMACS).unwrap();
    fs::write(&cert, certificate(1)).unwrap();

    let output = run(&[
        "verify-tree-decomposition",
        cert.to_str().unwrap(),
        "--dimacs",
        dimacs.to_str().unwrap(),
        "--report",
        report.to_str().unwrap(),
    ]);

    assert_eq!(output.status.code(), Some(0));
    assert!(output.stdout.is_empty());
    let report: serde_json::Value = serde_json::from_slice(&fs::read(report).unwrap()).unwrap();
    assert_eq!(report["status"], "accepted_upper_bound");
    assert_eq!(report["width_upper_bound"], 1);
    assert_eq!(report["source_dimacs_sha256"], sha256_hex(DIMACS));
    assert_eq!(
        report["certificate_sha256"],
        sha256_hex(certificate(1).as_bytes())
    );
    assert!(report["rejection_reason"].is_null());
    assert!(report["claim"]
        .as_str()
        .unwrap()
        .contains("not an optimality"));
}

#[test]
fn rejected_certificate_writes_rejection_report_and_exits_one() {
    let dir = TestDir::new();
    let dimacs = dir.file("input.cnf");
    let cert = dir.file("certificate.json");
    let report = dir.file("report.json");
    fs::write(&dimacs, DIMACS).unwrap();
    fs::write(&cert, certificate(2)).unwrap();

    let output = run(&[
        "verify-tree-decomposition",
        cert.to_str().unwrap(),
        "--dimacs",
        dimacs.to_str().unwrap(),
        "--report",
        report.to_str().unwrap(),
    ]);

    assert_eq!(output.status.code(), Some(1));
    let report: serde_json::Value =
        serde_json::from_slice(&fs::read(report).unwrap()).unwrap();
    assert_eq!(report["status"], "rejected");
    assert!(report["width_upper_bound"].is_null());
    assert!(report["rejection_reason"]
        .as_str()
        .unwrap()
        .contains("declared width"));
}

#[test]
fn malformed_certificate_is_rejected_and_printed_as_json() {
    let dir = TestDir::new();
    let dimacs = dir.file("input.cnf");
    let cert = dir.file("certificate.json");
    fs::write(&dimacs, DIMACS).unwrap();
    fs::write(&cert, "{").unwrap();

    let output = run(&[
        "verify-tree-decomposition",
        cert.to_str().unwrap(),
        "--dimacs",
        dimacs.to_str().unwrap(),
    ]);

    assert_eq!(output.status.code(), Some(1));
    let report: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(report["status"], "rejected");
    assert!(report["rejection_reason"]
        .as_str()
        .unwrap()
        .contains("invalid certificate JSON"));
}

#[test]
fn missing_input_and_unwritable_report_are_operational_errors() {
    let dir = TestDir::new();
    let cert = dir.file("certificate.json");
    fs::write(&cert, certificate(1)).unwrap();
    let missing = dir.file("missing.cnf");

    let missing_input = run(&[
        "verify-tree-decomposition",
        cert.to_str().unwrap(),
        "--dimacs",
        missing.to_str().unwrap(),
    ]);
    assert_eq!(missing_input.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&missing_input.stderr).contains("cannot read"));

    let dimacs = dir.file("input.cnf");
    fs::write(&dimacs, DIMACS).unwrap();
    let unwritable_report = dir.file("absent").join("report.json");
    let report_error = run(&[
        "verify-tree-decomposition",
        cert.to_str().unwrap(),
        "--dimacs",
        dimacs.to_str().unwrap(),
        "--report",
        unwritable_report.to_str().unwrap(),
    ]);
    assert_eq!(report_error.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&report_error.stderr).contains("cannot write report"));
}

#[test]
fn invalid_cli_arguments_exit_two() {
    let output = run(&[
        "verify-tree-decomposition",
        "certificate.json",
        "--wrong",
        "input.cnf",
    ]);
    assert_eq!(output.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&output.stderr).contains("Usage:"));
}
