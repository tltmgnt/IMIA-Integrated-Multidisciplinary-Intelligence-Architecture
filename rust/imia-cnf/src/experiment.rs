//! Typed metadata and artifact-integrity checks for bounded SAT experiments.
//! This module records finite runs; it does not execute solvers or prove P vs NP.

use crate::{is_well_formed, Formula};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;

pub const SAT_EXPERIMENT_SCHEMA: &str = "imia.p_vs_np.sat_experiment.v1";

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct ArtifactRef {
    pub uri: String,
    pub sha256: String,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct DatasetProvenance {
    pub family: String,
    pub source: String,
    pub version: String,
    pub license: String,
    pub input: ArtifactRef,
    pub normalizer: String,
    pub normalizer_version: String,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct ClauseWidthCount {
    pub width: u64,
    pub clauses: u64,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct FormulaMetrics {
    pub encoding: String,
    pub variable_count: u64,
    pub clause_count: u64,
    pub literal_count: u64,
    pub clause_width_histogram: Vec<ClauseWidthCount>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct SolverIdentity {
    pub name: String,
    pub version: String,
    pub source_revision: String,
    pub command: Vec<String>,
    pub configuration: Value,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct ExecutionEnvironment {
    pub started_at: String,
    pub completed_at: String,
    pub duration_ms: u64,
    pub wall_time_limit_ms: u64,
    pub memory_limit_bytes: Option<u64>,
    pub seed: Option<u64>,
    pub machine: BTreeMap<String, String>,
    pub toolchain: BTreeMap<String, String>,
    pub dependency_lock: Option<ArtifactRef>,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct SolverOutputs {
    pub outcome: String,
    pub exit_code: Option<i32>,
    pub timed_out: bool,
    pub stdout: ArtifactRef,
    pub stderr: ArtifactRef,
    pub result: ArtifactRef,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct SatExperimentManifest {
    pub schema: String,
    pub experiment_id: String,
    pub claim_id: String,
    pub branch: String,
    pub dataset: DatasetProvenance,
    pub formula: FormulaMetrics,
    pub solver: SolverIdentity,
    pub execution: ExecutionEnvironment,
    pub outputs: SolverOutputs,
    pub limitations: Vec<String>,
}

fn nonempty(value: &str) -> bool {
    !value.trim().is_empty()
}

fn valid_sha256(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
}

fn sha256_hex(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

fn validate_artifact(label: &str, artifact: &ArtifactRef, errors: &mut Vec<String>) {
    if !nonempty(&artifact.uri) {
        errors.push(format!("{label} URI is required"));
    }
    if !valid_sha256(&artifact.sha256) {
        errors.push(format!(
            "{label} SHA-256 must be 64 lowercase hexadecimal characters"
        ));
    }
}

impl SatExperimentManifest {
    /// Check metadata consistency without fetching any external URI.
    pub fn validate(&self) -> Vec<String> {
        let mut errors = Vec::new();
        if self.schema != SAT_EXPERIMENT_SCHEMA {
            errors.push("unsupported SAT experiment schema".into());
        }
        for (label, value) in [
            ("experiment_id", self.experiment_id.as_str()),
            ("claim_id", self.claim_id.as_str()),
            ("dataset family", self.dataset.family.as_str()),
            ("dataset source", self.dataset.source.as_str()),
            ("dataset version", self.dataset.version.as_str()),
            ("dataset license", self.dataset.license.as_str()),
            ("normalizer", self.dataset.normalizer.as_str()),
            (
                "normalizer_version",
                self.dataset.normalizer_version.as_str(),
            ),
            ("formula encoding", self.formula.encoding.as_str()),
            ("solver name", self.solver.name.as_str()),
            ("solver version", self.solver.version.as_str()),
            (
                "solver source_revision",
                self.solver.source_revision.as_str(),
            ),
            ("execution started_at", self.execution.started_at.as_str()),
            (
                "execution completed_at",
                self.execution.completed_at.as_str(),
            ),
        ] {
            if !nonempty(value) {
                errors.push(format!("{label} is required"));
            }
        }
        if self.branch != "BOUNDED_EXPLORATION" {
            errors.push("branch must be BOUNDED_EXPLORATION".into());
        }
        if self.formula.variable_count == 0 && self.formula.literal_count > 0 {
            errors.push("zero-variable formula cannot contain literals".into());
        }
        let mut clauses = 0_u64;
        let mut literals = 0_u64;
        for entry in &self.formula.clause_width_histogram {
            clauses = match clauses.checked_add(entry.clauses) {
                Some(v) => v,
                None => {
                    errors.push("clause-width histogram count overflow".into());
                    clauses
                }
            };
            literals = match entry
                .width
                .checked_mul(entry.clauses)
                .and_then(|n| literals.checked_add(n))
            {
                Some(v) => v,
                None => {
                    errors.push("clause-width histogram literal count overflow".into());
                    literals
                }
            };
        }
        if clauses != self.formula.clause_count {
            errors.push("clause-width histogram does not sum to clause_count".into());
        }
        if literals != self.formula.literal_count {
            errors.push("clause-width histogram does not sum to literal_count".into());
        }
        if self.solver.command.is_empty() || self.solver.command.iter().any(|s| !nonempty(s)) {
            errors.push("solver command must contain nonempty arguments".into());
        }
        if !self.solver.configuration.is_object() {
            errors.push("solver configuration must be a JSON object".into());
        }
        if self.execution.wall_time_limit_ms == 0 {
            errors.push("wall_time_limit_ms must be positive".into());
        }
        if self.execution.duration_ms > self.execution.wall_time_limit_ms {
            errors.push("observed duration exceeds declared wall-time limit".into());
        }
        if self.execution.machine.is_empty() {
            errors.push("machine metadata must be nonempty".into());
        }
        if self.execution.toolchain.is_empty() {
            errors.push("toolchain metadata must be nonempty".into());
        }
        if self.limitations.is_empty() || self.limitations.iter().any(|s| !nonempty(s)) {
            errors.push("explicit nonempty limitations are required".into());
        }
        validate_artifact("dataset input", &self.dataset.input, &mut errors);
        if let Some(lock) = &self.execution.dependency_lock {
            validate_artifact("dependency lock", lock, &mut errors);
        }
        for (label, artifact) in [
            ("stdout", &self.outputs.stdout),
            ("stderr", &self.outputs.stderr),
            ("solver result", &self.outputs.result),
        ] {
            validate_artifact(label, artifact, &mut errors);
        }
        match self.outputs.outcome.as_str() {
            "SAT" | "UNSAT" | "UNKNOWN" => {
                if self.outputs.exit_code != Some(0) || self.outputs.timed_out {
                    errors.push(
                        "SAT/UNSAT/UNKNOWN requires exit code 0 and timed_out=false".into(),
                    );
                }
            }
            "ERROR" => {
                if self.outputs.exit_code == Some(0) || self.outputs.timed_out {
                    errors.push(
                        "ERROR requires a nonzero or unavailable exit code and timed_out=false"
                            .into(),
                    );
                }
            }
            "TIMEOUT" => {
                if !self.outputs.timed_out || self.outputs.exit_code == Some(0) {
                    errors.push(
                        "TIMEOUT requires timed_out=true and a nonzero or unavailable exit code"
                            .into(),
                    );
                }
            }
            _ => errors.push("outcome must be SAT, UNSAT, UNKNOWN, ERROR, or TIMEOUT".into()),
        }
        errors
    }

    /// Also compare manifest counts with a parsed, well-formed CNF.
    pub fn validate_against_formula(&self, formula: &Formula) -> Vec<String> {
        let mut errors = self.validate();
        if !is_well_formed(formula) {
            errors.push("parsed CNF contains an out-of-range variable index".into());
        }
        let literals = formula.clauses.iter().try_fold(0_u64, |total, clause| {
            total.checked_add(clause.len() as u64)
        });
        let literals = match literals {
            Some(value) => value,
            None => {
                errors.push("parsed CNF literal count overflow".into());
                0
            }
        };
        let mut actual_histogram = BTreeMap::<u64, u64>::new();
        for clause in &formula.clauses {
            let width = clause.len() as u64;
            let count = actual_histogram.entry(width).or_insert(0);
            match count.checked_add(1) {
                Some(value) => *count = value,
                None => errors.push("parsed CNF clause-width histogram overflow".into()),
            }
        }
        let mut manifest_histogram = BTreeMap::<u64, u64>::new();
        for entry in &self.formula.clause_width_histogram {
            let count = manifest_histogram.entry(entry.width).or_insert(0);
            match count.checked_add(entry.clauses) {
                Some(value) => *count = value,
                None => errors.push("manifest clause-width histogram overflow".into()),
            }
        }
        if manifest_histogram != actual_histogram {
            errors.push("manifest clause-width histogram differs from parsed CNF".into());
        }
        if self.formula.variable_count != formula.variable_count as u64 {
            errors.push("manifest variable_count differs from parsed CNF".into());
        }
        if self.formula.clause_count != formula.clauses.len() as u64 {
            errors.push("manifest clause_count differs from parsed CNF".into());
        }
        if self.formula.literal_count != literals {
            errors.push("manifest literal_count differs from parsed CNF".into());
        }
        errors
    }

    /// Recompute all referenced digests from bytes supplied by the caller.
    pub fn verify_artifact_bytes(&self, artifacts: &BTreeMap<String, Vec<u8>>) -> Vec<String> {
        let mut errors = self.validate();
        let mut refs = vec![
            ("dataset input", &self.dataset.input),
            ("stdout", &self.outputs.stdout),
            ("stderr", &self.outputs.stderr),
            ("solver result", &self.outputs.result),
        ];
        if let Some(lock) = &self.execution.dependency_lock {
            refs.push(("dependency lock", lock));
        }
        for (label, reference) in refs {
            match artifacts.get(&reference.uri) {
                Some(bytes) if sha256_hex(bytes) == reference.sha256 => {}
                Some(_) => errors.push(format!("{label} digest mismatch: {}", reference.uri)),
                None => errors.push(format!("{label} bytes not supplied: {}", reference.uri)),
            }
        }
        errors
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::Literal;

    fn artifact(uri: &str, bytes: &[u8]) -> ArtifactRef {
        ArtifactRef {
            uri: uri.into(),
            sha256: sha256_hex(bytes),
        }
    }

    fn fixture() -> (SatExperimentManifest, BTreeMap<String, Vec<u8>>) {
        let input = b"p cnf 1 1\n1 0\n";
        let stdout = b"s SATISFIABLE\nv 1 0\n";
        let stderr = b"";
        let result = b"{\"status\":\"SAT\"}";
        let lock = b"Cargo.lock fixture";
        let manifest = SatExperimentManifest {
            schema: SAT_EXPERIMENT_SCHEMA.into(),
            experiment_id: "SAT-EXP-TEST-001".into(),
            claim_id: "PNP-CONJ-001".into(),
            branch: "BOUNDED_EXPLORATION".into(),
            dataset: DatasetProvenance {
                family: "synthetic-fixture".into(),
                source: "unit-test-only".into(),
                version: "1".into(),
                license: "test-fixture".into(),
                input: artifact("artifact://input.cnf", input),
                normalizer: "DIMACS-CNF".into(),
                normalizer_version: "fixture-1".into(),
            },
            formula: FormulaMetrics {
                encoding: "DIMACS-CNF".into(),
                variable_count: 1,
                clause_count: 1,
                literal_count: 1,
                clause_width_histogram: vec![ClauseWidthCount {
                    width: 1,
                    clauses: 1,
                }],
            },
            solver: SolverIdentity {
                name: "fixture-solver".into(),
                version: "0.0-test".into(),
                source_revision: "0123456789abcdef".into(),
                command: vec!["solver".into(), "input.cnf".into()],
                configuration: serde_json::json!({"deterministic": true}),
            },
            execution: ExecutionEnvironment {
                started_at: "2026-01-01T00:00:00Z".into(),
                completed_at: "2026-01-01T00:00:01Z".into(),
                duration_ms: 1000,
                wall_time_limit_ms: 5000,
                memory_limit_bytes: Some(1_000_000),
                seed: Some(7),
                machine: BTreeMap::from([("os".into(), "test-os".into())]),
                toolchain: BTreeMap::from([("rustc".into(), "test".into())]),
                dependency_lock: Some(artifact("artifact://Cargo.lock", lock)),
            },
            outputs: SolverOutputs {
                outcome: "SAT".into(),
                exit_code: Some(0),
                timed_out: false,
                stdout: artifact("artifact://stdout", stdout),
                stderr: artifact("artifact://stderr", stderr),
                result: artifact("artifact://result.json", result),
            },
            limitations: vec!["Synthetic fixture only; no complexity-theoretic result.".into()],
        };
        let bytes = BTreeMap::from([
            ("artifact://input.cnf".into(), input.to_vec()),
            ("artifact://Cargo.lock".into(), lock.to_vec()),
            ("artifact://stdout".into(), stdout.to_vec()),
            ("artifact://stderr".into(), stderr.to_vec()),
            ("artifact://result.json".into(), result.to_vec()),
        ]);
        (manifest, bytes)
    }

    #[test]
    fn valid_fixture_and_artifact_digests_pass() {
        let (m, bytes) = fixture();
        assert!(
            m.validate().is_empty(),
            "validation errors: {:?}",
            m.validate()
        );
        assert!(m.verify_artifact_bytes(&bytes).is_empty());
    }
    #[test]
    fn parsed_formula_counts_must_match() {
        let (m, _) = fixture();
        let f = Formula {
            variable_count: 1,
            clauses: vec![vec![Literal {
                variable_index: 0,
                positive: true,
            }]],
        };
        assert!(
            m.validate_against_formula(&f).is_empty(),
            "validation errors: {:?}",
            m.validate_against_formula(&f)
        );
        let wrong = Formula {
            variable_count: 2,
            clauses: vec![vec![Literal {
                variable_index: 1,
                positive: true,
            }]],
        };
        assert!(m
            .validate_against_formula(&wrong)
            .iter()
            .any(|e| e.contains("variable_count")));
    }
    #[test]
    fn malformed_formula_is_rejected() {
        let (m, _) = fixture();
        let f = Formula {
            variable_count: 0,
            clauses: vec![vec![Literal {
                variable_index: 0,
                positive: true,
            }]],
        };
        assert!(m
            .validate_against_formula(&f)
            .iter()
            .any(|e| e.contains("out-of-range")));
    }
    #[test]
    fn artifact_tampering_is_detected() {
        let (m, mut bytes) = fixture();
        bytes.insert("artifact://stdout".into(), b"tampered".to_vec());
        assert!(m
            .verify_artifact_bytes(&bytes)
            .iter()
            .any(|e| e.contains("stdout digest mismatch")));
    }
    #[test]
    fn missing_artifact_is_not_verified() {
        let (m, mut bytes) = fixture();
        bytes.remove("artifact://stderr");
        assert!(m
            .verify_artifact_bytes(&bytes)
            .iter()
            .any(|e| e.contains("stderr bytes not supplied")));
    }
    #[test]
    fn histogram_must_match_formula_counts() {
        let (mut m, _) = fixture();
        m.formula.clause_width_histogram[0].clauses = 2;
        assert!(m.validate().iter().any(|e| e.contains("histogram")));
    }
    #[test]
    fn parsed_formula_clause_width_histogram_must_match() {
        let (mut m, _) = fixture();
        m.formula.variable_count = 3;
        m.formula.clause_count = 2;
        m.formula.literal_count = 4;
        m.formula.clause_width_histogram = vec![ClauseWidthCount {
            width: 2,
            clauses: 2,
        }];
        let formula = Formula {
            variable_count: 3,
            clauses: vec![
                vec![Literal {
                    variable_index: 0,
                    positive: true,
                }],
                vec![
                    Literal {
                        variable_index: 0,
                        positive: true,
                    },
                    Literal {
                        variable_index: 1,
                        positive: true,
                    },
                    Literal {
                        variable_index: 2,
                        positive: true,
                    },
                ],
            ],
        };
        assert!(m.validate().is_empty());
        assert!(m
            .validate_against_formula(&formula)
            .iter()
            .any(|error| error.contains("clause-width histogram")));
    }

    #[test]
    fn outcome_exit_code_timeout_matrix_is_enforced() {
        // The capture contract uses conventional process semantics:
        // SAT/UNSAT/UNKNOWN => exit 0, no timeout;
        // ERROR => nonzero or unavailable exit, no timeout;
        // TIMEOUT => timeout flag and nonzero or unavailable exit.
        let cases = [
            ("SAT", Some(0), false, true),
            ("SAT", Some(1), false, false),
            ("SAT", Some(0), true, false),
            ("UNSAT", Some(0), false, true),
            ("UNSAT", None, false, false),
            ("UNKNOWN", Some(0), false, true),
            ("UNKNOWN", Some(1), false, false),
            ("UNKNOWN", Some(0), true, false),
            ("ERROR", Some(1), false, true),
            ("ERROR", None, false, true),
            ("ERROR", Some(0), false, false),
            ("ERROR", Some(1), true, false),
            ("TIMEOUT", Some(124), true, true),
            ("TIMEOUT", None, true, true),
            ("TIMEOUT", Some(0), true, false),
            ("TIMEOUT", Some(124), false, false),
        ];

        for (outcome, exit_code, timed_out, expected_valid) in cases {
            let (mut manifest, _) = fixture();
            manifest.outputs.outcome = outcome.into();
            manifest.outputs.exit_code = exit_code;
            manifest.outputs.timed_out = timed_out;
            assert_eq!(
                manifest.validate().is_empty(),
                expected_valid,
                "unexpected validation result for outcome={outcome}, exit_code={exit_code:?}, timed_out={timed_out}"
            );
        }
    }
    #[test]
    fn invalid_digest_syntax_is_rejected() {
        let (mut m, _) = fixture();
        m.dataset.input.sha256 = "not-a-digest".into();
        assert!(m.validate().iter().any(|e| e.contains("SHA-256")));
    }
}
